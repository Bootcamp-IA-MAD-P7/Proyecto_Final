"""Run candidate analysis engines over synthetic transcripts outside the worker."""

from __future__ import annotations

import platform
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import Literal, Protocol

from pydantic import ValidationError

from app.contract import Analysis, Transcript
from app.evaluation.corpus import PEDAGOGICAL_CORPUS, PedagogicalCorpusCase, corpus_fingerprint


class MetricSource(StrEnum):
    OBSERVED = "observed"
    SIMULATED = "simulated"
    UNAVAILABLE = "unavailable"


class CaseStatus(StrEnum):
    VALID = "valid"
    INVALID_OUTPUT = "invalid_output"
    EXECUTION_ERROR = "execution_error"
    CONTEXT_EXCEEDED = "context_exceeded"


@dataclass(frozen=True)
class CandidateDescriptor:
    """Identity and execution settings that make one candidate run traceable."""

    name: str
    revision: str
    configuration: Mapping[str, str]
    execution_kind: Literal["real_model", "test_double"]

    def __post_init__(self) -> None:
        if not self.name or not self.revision:
            raise ValueError("candidate name and revision must not be empty")
        if self.execution_kind not in {"real_model", "test_double"}:
            raise ValueError("candidate execution kind must be real_model or test_double")


class EvaluationCandidate(Protocol):
    descriptor: CandidateDescriptor

    def analyze(self, transcript: Transcript) -> object: ...


@dataclass(frozen=True)
class CandidateOutput:
    """A candidate response kept only in an explicitly external evaluation report."""

    payload: object
    raw_response: str


class ContextLimitExceeded(Exception):
    """The candidate refused an input rather than silently truncating it."""


@dataclass(frozen=True)
class Measurement:
    value: float | None
    source: MetricSource


@dataclass(frozen=True)
class CaseEvaluation:
    case_id: str
    status: CaseStatus
    latency_seconds: Measurement
    analysis: Analysis | None
    raw_response: str | None


@dataclass(frozen=True)
class EvaluationRun:
    """Machine-readable evidence for the later report, excluding source transcript text."""

    candidate: CandidateDescriptor
    corpus_sha256: str
    executed_at: datetime
    platform: str
    cases: tuple[CaseEvaluation, ...]
    peak_memory_mib: Measurement
    gpu_memory_mib: Measurement


MemoryProbe = Callable[[], float | None]


def _peak_memory_mib() -> float | None:
    """Return process peak RSS where the platform exposes it, otherwise no invented value."""
    try:
        import resource

        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    except ImportError:
        return None


def _unavailable_memory() -> float | None:
    return None


class EvaluationRunner:
    """Evaluate a candidate without importing worker, pipeline or model-registry code."""

    def __init__(
        self,
        memory_probe: MemoryProbe = _peak_memory_mib,
        gpu_memory_probe: MemoryProbe = _unavailable_memory,
    ) -> None:
        self._memory_probe = memory_probe
        self._gpu_memory_probe = gpu_memory_probe

    def run(
        self,
        candidate: EvaluationCandidate,
        corpus: tuple[PedagogicalCorpusCase, ...] = PEDAGOGICAL_CORPUS,
    ) -> EvaluationRun:
        metric_source = (
            MetricSource.SIMULATED
            if candidate.descriptor.execution_kind == "test_double"
            else MetricSource.OBSERVED
        )
        cases = tuple(self._evaluate_case(candidate, case, metric_source) for case in corpus)
        memory = self._memory_probe()
        gpu_memory = self._gpu_memory_probe()
        return EvaluationRun(
            candidate=candidate.descriptor,
            corpus_sha256=corpus_fingerprint(corpus),
            executed_at=datetime.now(UTC),
            platform=platform.platform(),
            cases=cases,
            peak_memory_mib=Measurement(
                value=memory,
                source=metric_source if memory is not None else MetricSource.UNAVAILABLE,
            ),
            gpu_memory_mib=Measurement(
                value=gpu_memory,
                source=metric_source if gpu_memory is not None else MetricSource.UNAVAILABLE,
            ),
        )

    @staticmethod
    def _evaluate_case(
        candidate: EvaluationCandidate,
        case: PedagogicalCorpusCase,
        metric_source: MetricSource,
    ) -> CaseEvaluation:
        started = time.perf_counter()
        raw_response: str | None = None
        try:
            output = candidate.analyze(case.transcript)
            raw_response = output.raw_response if isinstance(output, CandidateOutput) else None
            payload = output.payload if isinstance(output, CandidateOutput) else output
            analysis = Analysis.model_validate(payload)
        except ContextLimitExceeded:
            status = CaseStatus.CONTEXT_EXCEEDED
            analysis = None
            raw_response = None
        except ValidationError:
            status = CaseStatus.INVALID_OUTPUT
            analysis = None
        except Exception:
            # Candidate exception messages can include input text. Keep reports free of it.
            status = CaseStatus.EXECUTION_ERROR
            analysis = None
            raw_response = None
        else:
            status = CaseStatus.VALID
        return CaseEvaluation(
            case_id=case.case_id,
            status=status,
            latency_seconds=Measurement(time.perf_counter() - started, metric_source),
            analysis=analysis,
            raw_response=raw_response,
        )
