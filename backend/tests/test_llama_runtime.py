import io
import json
from pathlib import Path

import pytest

from app.inference import llama_runtime
from app.inference.llama_runtime import cgroup_peak_memory_mib, post_json


@pytest.mark.parametrize(("given", "expected"), [({}, 600.0), ({"timeout": 900.0}, 900.0)])
def test_post_json_waits_for_the_given_timeout(monkeypatch, given, expected) -> None:
    waits: list[float] = []

    def fake_urlopen(request, timeout):
        waits.append(timeout)
        return io.BytesIO(json.dumps({"ok": True}).encode("utf-8"))

    monkeypatch.setattr(llama_runtime, "urlopen", fake_urlopen)

    assert post_json("http://127.0.0.1:8089/completion", {}, **given) == {"ok": True}
    assert waits == [expected]


def test_cgroup_peak_memory_reports_the_whole_container_peak(tmp_path: Path) -> None:
    (tmp_path / "memory.peak").write_text(str(3 * 1024 * 1024), encoding="utf-8")

    assert cgroup_peak_memory_mib(tmp_path) == 3.0


def test_cgroup_peak_memory_is_unavailable_without_cgroup_v2_file(tmp_path: Path) -> None:
    assert cgroup_peak_memory_mib(tmp_path) is None


class StoppedProcess:
    """A llama-server process that exits before `/health` answers."""

    def __init__(self, returncode: int, stderr: list[str]) -> None:
        self.returncode = returncode
        self.stderr = iter(stderr)

    def poll(self) -> int:
        return self.returncode

    def wait(self, timeout: float | None = None) -> int:
        return self.returncode


def start_server_that_stops(returncode: int, stderr: list[str]) -> None:
    server = llama_runtime.LlamaCppServer(
        Path("llama-server"),
        Path("model.gguf"),
        llama_runtime.LlamaCppSettings(
            context_tokens=64, max_tokens=16, seed=42, temperature=0.2, gpu_layers=0
        ),
        popen=lambda *args, **kwargs: StoppedProcess(returncode, stderr),
    )
    with server:
        pass


@pytest.mark.parametrize(
    ("returncode", "stderr"),
    [
        (-9, []),
        (1, ["ggml_backend_cpu_buffer_type_alloc_buffer: failed to allocate buffer of size 1\n"]),
        (1, ["llama_init_from_model: Out of memory\n"]),
    ],
    ids=["killed-by-signal", "failed-to-allocate", "out-of-memory"],
)
def test_server_stopped_by_the_environment_is_interrupted(returncode, stderr) -> None:
    with pytest.raises(llama_runtime.LlamaServerInterrupted):
        start_server_that_stops(returncode, stderr)


@pytest.mark.parametrize(
    "stderr",
    [
        ["llama_model_load: error loading model: unknown model architecture\n"],
        ["couldn't bind HTTP server socket: Address already in use\n"],
    ],
    ids=["incompatible-gguf", "port-in-use"],
)
def test_server_stopped_by_its_own_error_is_not_interrupted(stderr) -> None:
    with pytest.raises(RuntimeError) as error:
        start_server_that_stops(1, stderr)

    assert not isinstance(error.value, llama_runtime.LlamaServerInterrupted)
