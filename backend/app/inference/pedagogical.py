"""Pedagogical `Analyzer` using the local, validated llama.cpp model."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path
from urllib.error import HTTPError, URLError

from pydantic import ValidationError

from app.contract import Analysis, AnalysisItem, JobErrorCode, Segment, Transcript
from app.inference.llama_runtime import (
    JsonRequest,
    LlamaCppServer,
    LlamaCppSettings,
    LlamaServerInterrupted,
    post_json,
)
from app.inference.pedagogical_prompt import (
    ANALYSIS_SCHEMA,
    SYSTEM_MESSAGE,
    render_prompt,
)
from app.inference.pipeline import PipelineError

UNAVAILABLE_MESSAGE = "El modelo de análisis pedagógico no está disponible."
INVALID_ANALYSIS_MESSAGE = "El análisis pedagógico generado no es válido."
TIMEOUT_MESSAGE = "El análisis pedagógico ha agotado el tiempo disponible."
NEGATION_TOKENS = frozenset({"no", "nunca", "sin"})


def _unavailable() -> PipelineError:
    return PipelineError(JobErrorCode.PROCESSING_UNAVAILABLE, UNAVAILABLE_MESSAGE, retryable=True)


def _invalid() -> PipelineError:
    return PipelineError(JobErrorCode.PROCESSING_FAILED, INVALID_ANALYSIS_MESSAGE)


def _timeout() -> PipelineError:
    return PipelineError(JobErrorCode.PROCESSING_FAILED, TIMEOUT_MESSAGE, retryable=False)


def _is_timeout(error: Exception) -> bool:
    if isinstance(error, TimeoutError):
        return True
    reason = getattr(error, "reason", None)
    return isinstance(reason, TimeoutError)


def _is_transient_transport(error: Exception) -> bool:
    """Only network failures and server-side HTTP failures can benefit from a retry."""
    return not isinstance(error, HTTPError) or error.code >= 500


class PedagogicalAnalyzer:
    """Analyze all transcript content locally, rejecting invalid or partial responses."""

    def __init__(
        self,
        binary: Path,
        model: Path,
        *,
        context_tokens: int,
        max_tokens: int,
        context_overhead_tokens: int,
        seed: int,
        temperature: float,
        gpu_layers: int,
        port: int = 8089,
        request: JsonRequest = post_json,
        server_factory: Callable[..., LlamaCppServer] = LlamaCppServer,
    ) -> None:
        self._binary, self._model = binary, model
        self._context_tokens, self._max_tokens = context_tokens, max_tokens
        self._overhead, self._seed, self._temperature = (
            context_overhead_tokens,
            seed,
            temperature,
        )
        self._gpu_layers, self._port, self._request, self._server_factory = (
            gpu_layers,
            port,
            request,
            server_factory,
        )
        self._server: LlamaCppServer | None = None

    def load(self) -> None:
        if not self._binary.is_file() or not self._model.is_file():
            raise _invalid()
        self._server = self._server_factory(
            self._binary,
            self._model,
            LlamaCppSettings(
                context_tokens=self._context_tokens,
                max_tokens=self._max_tokens,
                seed=self._seed,
                temperature=self._temperature,
                gpu_layers=self._gpu_layers,
                context_overhead_tokens=self._overhead,
                disable_thinking=True,
            ),
            port=self._port,
        )
        try:
            self._server.__enter__()
        except PipelineError:
            self.close()
            raise
        except LlamaServerInterrupted as error:
            self.close()
            raise _unavailable() from error
        except (OSError, TimeoutError, URLError) as error:
            self.close()
            if _is_transient_transport(error):
                raise _unavailable() from error
            raise _invalid() from error
        except Exception:
            self.close()
            raise _invalid() from None

    def close(self) -> None:
        if self._server is not None:
            self._server.__exit__(None, None, None)
            self._server = None

    def analyze(self, transcript: Transcript) -> Analysis:
        if self._server is None:
            raise _unavailable()
        try:
            partials = [self._analyze_chunk(chunk) for chunk in self._chunks(transcript)]
            return self._consolidate(partials)
        except PipelineError:
            raise
        except (OSError, TimeoutError, URLError) as error:
            if _is_timeout(error):
                raise _timeout() from error
            if _is_transient_transport(error):
                raise _unavailable() from error
            raise _invalid() from error
        except Exception:
            raise _invalid() from None

    def _chunks(self, transcript: Transcript) -> list[Transcript]:
        chunks: list[list[Segment]] = []
        current: list[Segment] = []
        for segment in transcript.segments:
            for piece in self._split_segment(transcript, segment):
                candidate = [*current, piece]
                if current and not self._fits(transcript, candidate):
                    chunks.append(current)
                    current = (
                        [current[-1], piece]
                        if self._fits(transcript, [current[-1], piece])
                        else [piece]
                    )
                else:
                    current = candidate
        if current:
            chunks.append(current)
        return [Transcript(speakers=transcript.speakers, segments=segments) for segments in chunks]

    def _split_segment(self, transcript: Transcript, segment: Segment) -> list[Segment]:
        if self._fits(transcript, [segment]):
            return [segment]
        words = re.findall(r"\S+\s*", segment.text)
        if not words:
            raise ValueError("a transcript segment cannot fit the configured context")
        pieces: list[Segment] = []
        content_start = 0
        overlap_words = 12
        while content_start < len(words):
            window_start = max(0, content_start - overlap_words)
            end = content_start + 1
            while end <= len(words) and self._fits_text(
                transcript, segment, "".join(words[window_start:end])
            ):
                end += 1
            if end == content_start + 1:
                raise ValueError("a transcript fragment cannot fit the configured context")
            text = "".join(words[window_start : end - 1])
            pieces.append(
                segment.model_copy(
                    update={
                        "segment_id": f"{segment.segment_id}-part-{len(pieces) + 1}",
                        "text": text,
                    }
                )
            )
            content_start = end - 1
        return pieces

    def _fits_text(self, transcript: Transcript, segment: Segment, text: str) -> bool:
        return self._fits(transcript, [segment.model_copy(update={"text": text})])

    def _fits(self, transcript: Transcript, segments: list[Segment]) -> bool:
        prompt = render_prompt(Transcript(speakers=transcript.speakers, segments=segments))
        used = self._message_token_count(prompt) + self._max_tokens + self._overhead
        return used <= self._context_tokens

    def _token_count(self, content: str) -> int:
        response = self._request(f"{self._endpoint}/tokenize", {"content": content})
        tokens = response.get("tokens")
        if not isinstance(tokens, list):
            raise ValueError("llama.cpp tokenization response is invalid")
        return len(tokens)

    def _message_token_count(self, prompt: str) -> int:
        """Ask llama.cpp to apply the model chat template before tokenization."""
        rendered = self._request(
            f"{self._endpoint}/apply-template",
            {
                "messages": [
                    {"role": "system", "content": SYSTEM_MESSAGE},
                    {"role": "user", "content": prompt},
                ]
            },
        )
        content = rendered.get("prompt")
        if not isinstance(content, str):
            raise ValueError("llama.cpp template response is invalid")
        return self._token_count(content)

    @property
    def _endpoint(self) -> str:
        assert self._server is not None
        return self._server.endpoint

    def _analyze_chunk(self, transcript: Transcript) -> Analysis:
        prompt = render_prompt(transcript)
        response = self._request(
            f"{self._endpoint}/v1/chat/completions",
            {
                "messages": [
                    {"role": "system", "content": SYSTEM_MESSAGE},
                    {"role": "user", "content": prompt},
                ],
                "temperature": self._temperature,
                "seed": self._seed,
                "max_tokens": self._max_tokens,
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
        try:
            content = response["choices"][0]["message"]["content"]  # type: ignore[index]
            if not isinstance(content, str):
                raise ValueError("completion is not text")
            return Analysis.model_validate(json.loads(content))
        except (
            KeyError,
            IndexError,
            TypeError,
            ValueError,
            ValidationError,
        ) as error:
            raise ValueError("llama.cpp returned an invalid pedagogical analysis") from error

    @staticmethod
    def _consolidate(partials: list[Analysis]) -> Analysis:
        summaries: list[str] = []
        items: list[AnalysisItem] = []
        seen_items: set[tuple[str, str]] = set()
        for partial in partials:
            PedagogicalAnalyzer._add_summary(summaries, partial.general_summary)
            for item in partial.items:
                key = (item.category.value, item.content)
                if key not in seen_items:
                    seen_items.add(key)
                    items.append(item)
        return Analysis(
            general_summary="\n\n".join(summaries),
            items=[
                item.model_copy(update={"item_id": f"analysis-{index:04d}"})
                for index, item in enumerate(items, 1)
            ],
        )

    @staticmethod
    def _add_summary(summaries: list[str], summary: str) -> None:
        """Keep distinct summaries unless one safely contains all information of the other."""
        if not summary:
            return
        for index, current in enumerate(summaries):
            if PedagogicalAnalyzer._strictly_subsumes(current, summary):
                return
            if PedagogicalAnalyzer._strictly_subsumes(summary, current):
                summaries[index] = summary
                return
        summaries.append(summary)

    @staticmethod
    def _strictly_subsumes(candidate: str, other: str) -> bool:
        """Recognize only an ordered, non-negated token extension; keep original text unchanged."""
        if candidate == other:
            return True
        candidate_tokens = candidate.split()
        other_tokens = other.split()
        if len(candidate_tokens) <= len(other_tokens):
            return False
        additions = {token.casefold() for token in set(candidate_tokens) - set(other_tokens)}
        if additions & NEGATION_TOKENS:
            return False
        position = 0
        for token in candidate_tokens:
            if position < len(other_tokens) and token == other_tokens[position]:
                position += 1
        return position == len(other_tokens)
