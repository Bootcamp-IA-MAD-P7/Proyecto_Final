"""Offline evaluation utilities for model candidates.

They are intentionally independent from the worker and its inference pipeline.
"""

from app.evaluation.corpus import PEDAGOGICAL_CORPUS
from app.evaluation.runner import (
    CandidateDescriptor,
    EvaluationCandidate,
    EvaluationRunner,
    MetricSource,
)

__all__ = [
    "PEDAGOGICAL_CORPUS",
    "CandidateDescriptor",
    "EvaluationCandidate",
    "EvaluationRunner",
    "MetricSource",
]
