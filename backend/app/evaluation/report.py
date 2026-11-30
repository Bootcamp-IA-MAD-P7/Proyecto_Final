"""Write reproducible evaluation evidence outside a Git worktree."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.evaluation.runner import EvaluationRun


def _is_inside_git_worktree(path: Path) -> bool:
    return any((ancestor / ".git").exists() for ancestor in (path, *path.parents))


def _measurement(value: object) -> dict[str, object]:
    return {"value": value.value, "source": value.source.value}  # type: ignore[attr-defined]


def _run_summary(run: EvaluationRun) -> dict[str, object]:
    return {
        "candidate": {
            "name": run.candidate.name,
            "revision": run.candidate.revision,
            "configuration": dict(sorted(run.candidate.configuration.items())),
        },
        "corpus_sha256": run.corpus_sha256,
        "executed_at": run.executed_at.astimezone(UTC).isoformat(),
        "platform": run.platform,
        "peak_memory_mib": _measurement(run.peak_memory_mib),
        "gpu_memory_mib": _measurement(run.gpu_memory_mib),
        "cases": [
            {
                "case_id": case.case_id,
                "status": case.status.value,
                "latency_seconds": _measurement(case.latency_seconds),
                "analysis_valid": case.analysis is not None,
            }
            for case in run.cases
        ],
    }


def write_reports(
    runs: Sequence[EvaluationRun],
    output_dir: Path,
    *,
    execution_metadata: Mapping[str, object],
    limitations: Sequence[str],
) -> tuple[Path, Path, Path]:
    """Write summary JSON/Markdown and complete synthetic answers outside the repository."""
    destination = output_dir.resolve()
    if _is_inside_git_worktree(destination):
        raise ValueError("evaluation output must be outside a Git worktree")
    if not runs:
        raise ValueError("at least one evaluation run is required")
    destination.mkdir(parents=True, exist_ok=True)
    report = {
        "schema_version": "1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "execution": dict(execution_metadata),
        "limitations": list(limitations),
        "runs": [_run_summary(run) for run in runs],
    }
    responses = {
        "schema_version": "1.0",
        "synthetic_only": True,
        "runs": [
            {
                "corpus_sha256": run.corpus_sha256,
                "cases": [
                    {
                        "case_id": case.case_id,
                        "status": case.status.value,
                        "raw_response": case.raw_response,
                        "analysis": case.analysis.model_dump(mode="json")
                        if case.analysis is not None
                        else None,
                    }
                    for case in run.cases
                ],
            }
            for run in runs
        ],
    }
    json_path = destination / "report.json"
    responses_path = destination / "responses.json"
    markdown_path = destination / "report.md"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    responses_path.write_text(
        json.dumps(responses, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    markdown_path.write_text(_markdown(report), encoding="utf-8")
    return json_path, responses_path, markdown_path


def _markdown(report: Mapping[str, Any]) -> str:
    lines = [
        "# Informe de evaluación pedagógica",
        "",
        "Este informe solo resume métricas y huellas. Las respuestas sintéticas completas están "
        "en `responses.json`, fuera de Git.",
        "",
        "| Repetición | Candidato | Válidos | Contexto excedido | Inválidos | Errores |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for index, run in enumerate(report["runs"], start=1):
        statuses = [case["status"] for case in run["cases"]]
        lines.append(
            "| {index} | {candidate} | {valid} | {context} | {invalid} | {errors} |".format(
                index=index,
                candidate=run["candidate"]["name"],
                valid=statuses.count("valid"),
                context=statuses.count("context_exceeded"),
                invalid=statuses.count("invalid_output"),
                errors=statuses.count("execution_error"),
            )
        )
    lines.extend(["", "## Limitaciones", ""])
    lines.extend(f"- {item}" for item in report["limitations"])
    return "\n".join(lines) + "\n"
