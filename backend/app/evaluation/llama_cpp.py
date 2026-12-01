"""Local llama.cpp integration used only by the offline model evaluator."""

from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass

from app.contract import Transcript
from app.evaluation.runner import (
    CandidateDescriptor,
    CandidateOutput,
    ContextLimitExceeded,
)
from app.inference.llama_runtime import (
    JsonRequest,
    LlamaCppServer,
    LlamaCppSettings,
    post_json,
)
from app.inference.pedagogical_prompt import (
    ANALYSIS_SCHEMA,
    PEDAGOGICAL_INSTRUCTIONS,  # noqa: F401  (public evaluator compatibility)
    PROMPT_PROFILE_VERSION,
    SYSTEM_MESSAGE,
    context_budget_input,
    prompt_fingerprint,
    render_prompt,
)

__all__ = [
    "LlamaCppCandidate",
    "LlamaCppServer",
    "LlamaCppSettings",
    "ModelArtifact",
    "nvidia_device_metadata",
    "nvidia_memory_mib",
]


@dataclass(frozen=True)
class ModelArtifact:
    """Immutable metadata of a locally prepared GGUF file."""

    name: str
    repository: str
    revision: str
    filename: str
    sha256: str
    quantization: str
    license_name: str


class LlamaCppCandidate:
    """An `EvaluationCandidate` backed by an already-running local llama-server."""

    def __init__(
        self,
        endpoint: str,
        artifact: ModelArtifact,
        settings: LlamaCppSettings,
        *,
        request: JsonRequest = post_json,
    ) -> None:
        self._endpoint = endpoint.rstrip("/")
        self._settings = settings
        self._request = request
        self.descriptor = CandidateDescriptor(
            name=artifact.name,
            revision=artifact.revision,
            configuration={
                "backend": "llama.cpp",
                "model_repository": artifact.repository,
                "model_filename": artifact.filename,
                "model_sha256": artifact.sha256,
                "quantization": artifact.quantization,
                "license": artifact.license_name,
                "context_tokens": str(settings.context_tokens),
                "max_tokens": str(settings.max_tokens),
                "seed": str(settings.seed),
                "temperature": str(settings.temperature),
                "gpu_layers": str(settings.gpu_layers),
                "context_overhead_tokens": str(settings.context_overhead_tokens),
                "thinking_mode": "disabled" if settings.disable_thinking else "default",
                "prompt_profile_version": PROMPT_PROFILE_VERSION,
                "prompt_sha256": prompt_fingerprint(),
            },
            execution_kind="real_model",
        )

    def analyze(self, transcript: Transcript) -> CandidateOutput:
        prompt = render_prompt(transcript)
        tokens = self._token_count(context_budget_input(prompt))
        if (
            tokens + self._settings.max_tokens + self._settings.context_overhead_tokens
            > self._settings.context_tokens
        ):
            raise ContextLimitExceeded("synthetic input exceeds configured context")
        try:
            response = self._request(
                f"{self._endpoint}/v1/chat/completions",
                {
                    "messages": [
                        {
                            "role": "system",
                            "content": SYSTEM_MESSAGE,
                        },
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": self._settings.temperature,
                    "seed": self._settings.seed,
                    "max_tokens": self._settings.max_tokens,
                    "response_format": {
                        "type": "json_schema",
                        "json_schema": {
                            "name": "analysis",
                            "schema": ANALYSIS_SCHEMA,
                            "strict": True,
                        },
                    },
                },
            )
        except Exception as error:
            if _is_context_error(error):
                raise ContextLimitExceeded("llama.cpp rejected the configured context") from error
            raise
        try:
            content = response["choices"][0]["message"]["content"]  # type: ignore[index]
        except (KeyError, IndexError, TypeError) as error:
            raise ValueError("llama.cpp response has no completion content") from error
        if not isinstance(content, str):
            raise ValueError("llama.cpp completion content is not text")
        return CandidateOutput(payload=json.loads(content), raw_response=content)

    def _token_count(self, prompt: str) -> int:
        response = self._request(f"{self._endpoint}/tokenize", {"content": prompt})
        tokens = response.get("tokens")
        if not isinstance(tokens, list):
            raise ValueError("llama.cpp tokenization response is invalid")
        return len(tokens)


def _is_context_error(error: Exception) -> bool:
    message = str(error).lower()
    return "context" in message and any(word in message for word in ("exceed", "limit", "size"))


def nvidia_memory_mib() -> float | None:
    """Return an observed GPU-memory sample, or None when NVIDIA tooling is unavailable."""
    try:
        completed = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            capture_output=True,
            check=True,
            text=True,
            timeout=10,
        )
        values = [float(line.strip()) for line in completed.stdout.splitlines() if line.strip()]
        return max(values) if values else None
    except (FileNotFoundError, subprocess.SubprocessError, ValueError):
        return None


def nvidia_device_metadata() -> dict[str, object]:
    """Return only observed NVIDIA device metadata; never infer a GPU from configuration."""
    try:
        completed = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"],
            capture_output=True,
            check=True,
            text=True,
            timeout=10,
        )
        devices = [line.strip() for line in completed.stdout.splitlines() if line.strip()]
        version = subprocess.run(
            ["nvidia-smi"], capture_output=True, check=True, text=True, timeout=10
        )
        cuda = re.search(r"CUDA Version:\s*([^\s]+)", version.stdout)
        return {
            "available": True,
            "devices": devices,
            "cuda_version": cuda.group(1) if cuda else "unavailable",
        }
    except (FileNotFoundError, subprocess.SubprocessError):
        return {"available": False}
