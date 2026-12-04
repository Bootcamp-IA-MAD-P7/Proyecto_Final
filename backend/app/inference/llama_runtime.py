"""Shared, process-owned llama.cpp primitives for local inference."""

from __future__ import annotations

import json
import subprocess
import time
from collections import deque
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from threading import Thread
from urllib.error import URLError
from urllib.request import Request, urlopen

JsonRequest = Callable[[str, Mapping[str, object]], Mapping[str, object]]
MEMORY_FAILURE_MARKERS = ("failed to allocate", "out of memory")


class LlamaServerInterrupted(RuntimeError):
    """llama-server stopped before becoming ready for an environment reason, such as memory."""


def cgroup_peak_memory_mib(root: Path = Path("/sys/fs/cgroup")) -> float | None:
    """Return the cgroup-v2 peak for the whole container, not only Python or llama-server."""
    try:
        value = int((root / "memory.peak").read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None
    return value / (1024 * 1024)


@dataclass(frozen=True)
class LlamaCppSettings:
    """Runtime settings shared by evaluation and production adapters."""

    context_tokens: int
    max_tokens: int
    seed: int
    temperature: float
    gpu_layers: int
    context_overhead_tokens: int = 512
    disable_thinking: bool = False

    def __post_init__(self) -> None:
        if self.context_tokens < 1 or self.max_tokens < 1 or self.context_overhead_tokens < 0:
            raise ValueError("context settings must not be negative")
        if self.max_tokens >= self.context_tokens:
            raise ValueError("max_tokens must leave room for the prompt")
        if self.gpu_layers < 0:
            raise ValueError("gpu_layers must not be negative")


DEFAULT_REQUEST_TIMEOUT_SECONDS = 600.0
"""On CPU a full context of Qwen3-8B takes minutes; 120 s cut the analysis of a short lesson."""


def post_json(
    url: str,
    payload: Mapping[str, object],
    *,
    timeout: float = DEFAULT_REQUEST_TIMEOUT_SECONDS,
) -> Mapping[str, object]:
    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=timeout) as response:
        data = json.loads(response.read().decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("llama.cpp returned a non-object response")
    return data


class LlamaCppServer:
    """Run one local llama-server and terminate it deterministically."""

    def __init__(
        self,
        binary: Path,
        model_path: Path,
        settings: LlamaCppSettings,
        *,
        port: int = 8080,
        popen: Callable[..., subprocess.Popen[str]] = subprocess.Popen,
    ) -> None:
        self._binary = binary
        self._model_path = model_path
        self._settings = settings
        self._port = port
        self._popen = popen
        self._process: subprocess.Popen[str] | None = None
        self._stderr_tail: deque[str] = deque(maxlen=40)
        self._stderr_thread: Thread | None = None
        self.startup_seconds: float | None = None

    @property
    def endpoint(self) -> str:
        return f"http://127.0.0.1:{self._port}"

    def __enter__(self) -> LlamaCppServer:
        started = time.perf_counter()
        try:
            self._process = self._popen(
                self.command,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
            )
            self._start_stderr_drain()
            self._wait_until_ready()
            self.startup_seconds = time.perf_counter() - started
            return self
        except Exception:
            self._shutdown()
            raise

    @property
    def command(self) -> list[str]:
        """Return the pinned b9879-compatible server invocation without starting it."""
        command = [
            str(self._binary),
            "--model",
            str(self._model_path),
            "--host",
            "127.0.0.1",
            "--port",
            str(self._port),
            "--ctx-size",
            str(self._settings.context_tokens),
            "--n-predict",
            str(self._settings.max_tokens),
            "--n-gpu-layers",
            str(self._settings.gpu_layers),
            "--no-context-shift",
            # Every fragment is a new prompt: a host-memory prompt cache (8 GiB by default) only
            # grows until the worker runs out of memory on a one-hour class (rehearsal of #121).
            "--cache-ram",
            "0",
            "--jinja",
        ]
        if self._settings.disable_thinking:
            command.extend(("--reasoning", "off"))
        return command

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self._shutdown()

    def _start_stderr_drain(self) -> None:
        if self._process is None or self._process.stderr is None:
            return

        def drain() -> None:
            for line in self._process.stderr:
                self._stderr_tail.append(line[:512])

        self._stderr_thread = Thread(target=drain, daemon=True)
        self._stderr_thread.start()

    def _shutdown(self) -> None:
        if self._process is None:
            return
        process, self._process = self._process, None
        if process.poll() is None:
            process.terminate()
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=15)
        if self._stderr_thread is not None:
            self._stderr_thread.join(timeout=1)

    def _startup_error(self) -> RuntimeError:
        stderr = [line.lower() for line in self._stderr_tail]
        returncode = self._process.poll() if self._process is not None else None
        # A signal (SIGKILL from the OOM killer) or a failed allocation is transient (#156).
        if returncode is not None and returncode < 0:
            return LlamaServerInterrupted(f"llama.cpp server was stopped by signal {-returncode}")
        if any(marker in line for line in stderr for marker in MEMORY_FAILURE_MARKERS):
            return LlamaServerInterrupted("llama.cpp server ran out of memory while starting")
        if any("address already in use" in line for line in stderr):
            return RuntimeError(f"llama.cpp server port {self._port} is already in use")
        return RuntimeError("llama.cpp server stopped before becoming ready")

    def _wait_until_ready(self) -> None:
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            if self._process is not None and self._process.poll() is not None:
                if self._stderr_thread is not None:
                    self._stderr_thread.join(timeout=1)
                raise self._startup_error()
            try:
                with urlopen(f"{self.endpoint}/health", timeout=2) as response:
                    if response.status == 200:
                        return
            except URLError:
                time.sleep(0.5)
        raise TimeoutError("llama.cpp server did not become ready")
