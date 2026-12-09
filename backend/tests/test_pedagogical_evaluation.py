from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass, replace
from io import StringIO
from pathlib import Path

import pytest

from app.contract import Analysis, AnalysisCategory, AnalysisItem, Transcript
from app.evaluation.corpus import (
    ALL_CATEGORIES,
    PEDAGOGICAL_CORPUS,
    PedagogicalExpectations,
    corpus_fingerprint,
    validate_synthetic_corpus,
)
from app.evaluation.llama_cpp import (
    PEDAGOGICAL_INSTRUCTIONS,
    PROMPT_PROFILE_VERSION,
    LlamaCppCandidate,
    LlamaCppServer,
    LlamaCppSettings,
    ModelArtifact,
    prompt_fingerprint,
    render_prompt,
)
from app.evaluation.report import write_reports
from app.evaluation.runner import (
    CandidateDescriptor,
    CandidateOutput,
    CaseStatus,
    EvaluationRunner,
    MetricSource,
)
from app.inference.pedagogical_prompt import SYSTEM_MESSAGE


@dataclass
class StubCandidate:
    descriptor: CandidateDescriptor
    result: object

    def analyze(self, transcript: Transcript) -> object:
        return self.result


def valid_analysis() -> Analysis:
    return Analysis(
        general_summary="Resumen sintético.",
        items=[
            AnalysisItem(
                item_id="item-1",
                category=AnalysisCategory.VOCABULARY,
                content="Palabra sintética.",
            )
        ],
    )


def test_synthetic_corpus_covers_contract_categories_and_negative_cases() -> None:
    categories = set().union(
        *(case.expectations.relevant_categories for case in PEDAGOGICAL_CORPUS)
    )
    tags = set().union(*(case.tags for case in PEDAGOGICAL_CORPUS))

    assert categories == set(ALL_CATEGORIES)
    expected_tags = {
        "negative",
        "empty-categories",
        "duplicate",
        "irrelevant",
        "long-input",
        "untrusted-input",
    }
    assert expected_tags <= tags
    assert all(case.source == "synthetic" for case in PEDAGOGICAL_CORPUS)
    assert all(case.expectations.summary_expected for case in PEDAGOGICAL_CORPUS)
    assert all(
        not (case.expectations.relevant_categories & case.expectations.justified_empty_categories)
        for case in PEDAGOGICAL_CORPUS
    )


def test_corpus_contains_only_contract_categories_and_has_stable_fingerprint() -> None:
    valid_categories = set(AnalysisCategory)

    assert all(
        case.expectations.relevant_categories <= valid_categories
        and case.expectations.justified_empty_categories <= valid_categories
        for case in PEDAGOGICAL_CORPUS
    )
    assert corpus_fingerprint() == corpus_fingerprint()
    assert len(corpus_fingerprint()) == 64


def test_corpus_fingerprint_changes_when_human_review_expectations_change() -> None:
    first = PEDAGOGICAL_CORPUS[0]
    changed = replace(
        first,
        expectations=PedagogicalExpectations(
            summary_expected=first.expectations.summary_expected,
            relevant_categories=first.expectations.relevant_categories,
            justified_empty_categories=first.expectations.justified_empty_categories,
            review_notes=("Different human-review guidance.",),
        ),
    )

    assert corpus_fingerprint((first,)) != corpus_fingerprint((changed,))


def test_synthetic_corpus_rejects_participant_identifiers_and_sensitive_patterns() -> None:
    first = PEDAGOGICAL_CORPUS[0]
    identified_speaker = first.transcript.speakers[0].model_copy(
        update={"participant_id": "person-1"}
    )
    identified = replace(
        first,
        transcript=first.transcript.model_copy(update={"speakers": [identified_speaker]}),
    )
    sensitive_segment = first.transcript.segments[0].model_copy(
        update={"text": "Contacto: synthetic@example.test"}
    )
    sensitive = replace(
        first,
        transcript=first.transcript.model_copy(update={"segments": [sensitive_segment]}),
    )
    non_synthetic = replace(first, source="authorized")

    with pytest.raises(ValueError, match="participant identifier"):
        validate_synthetic_corpus((identified,))
    with pytest.raises(ValueError, match="sensitive text pattern"):
        validate_synthetic_corpus((sensitive,))
    with pytest.raises(ValueError, match="not synthetic"):
        validate_synthetic_corpus((non_synthetic,))


def test_runner_records_a_valid_test_double_as_simulated_metrics() -> None:
    candidate = StubCandidate(
        CandidateDescriptor(
            name="synthetic-double",
            revision="test-revision",
            configuration={"temperature": "0"},
            execution_kind="test_double",
        ),
        valid_analysis(),
    )

    run = EvaluationRunner(memory_probe=lambda: 12.5, gpu_memory_probe=lambda: 4.0).run(
        candidate, PEDAGOGICAL_CORPUS[:1]
    )

    assert run.corpus_sha256 == corpus_fingerprint(PEDAGOGICAL_CORPUS[:1])
    assert run.candidate.configuration == {"temperature": "0"}
    assert run.cases[0].status is CaseStatus.VALID
    assert run.cases[0].analysis == valid_analysis()
    assert run.cases[0].latency_seconds.source is MetricSource.SIMULATED
    assert run.peak_memory_mib.value == 12.5
    assert run.peak_memory_mib.source is MetricSource.SIMULATED
    assert run.gpu_memory_mib.value == 4.0
    assert run.gpu_memory_mib.source is MetricSource.SIMULATED


def test_runner_marks_invalid_contract_output_without_stopping_other_cases() -> None:
    candidate = StubCandidate(
        CandidateDescriptor("invalid-double", "test-revision", {}, "test_double"),
        {"general_summary": "", "items": [{"item_id": "bad", "category": "not-a-category"}]},
    )

    run = EvaluationRunner(memory_probe=lambda: None).run(candidate, PEDAGOGICAL_CORPUS[:2])

    assert [case.status for case in run.cases] == [
        CaseStatus.INVALID_OUTPUT,
        CaseStatus.INVALID_OUTPUT,
    ]
    assert all(case.analysis is None for case in run.cases)
    assert run.peak_memory_mib.source is MetricSource.UNAVAILABLE
    assert run.peak_memory_mib.value is None


def test_runner_records_execution_errors_without_exposing_candidate_message() -> None:
    class FailingCandidate:
        descriptor = CandidateDescriptor("failing-double", "test-revision", {}, "test_double")

        def analyze(self, transcript: Transcript) -> object:
            raise RuntimeError("synthetic transcript must not be reported")

    run = EvaluationRunner(memory_probe=lambda: 1.0).run(FailingCandidate(), PEDAGOGICAL_CORPUS[:1])

    assert run.cases[0].status is CaseStatus.EXECUTION_ERROR
    assert run.cases[0].analysis is None
    assert "synthetic transcript must not be reported" not in repr(run)


def test_candidate_descriptor_requires_traceable_identity() -> None:
    with pytest.raises(ValueError, match="name and revision"):
        CandidateDescriptor("", "revision-1", {}, "test_double")
    with pytest.raises(ValueError, match="execution kind"):
        CandidateDescriptor("candidate", "revision-1", {}, "unsupported")  # type: ignore[arg-type]


def test_llama_candidate_uses_json_schema_and_validates_context_before_generation() -> None:
    artifact = ModelArtifact(
        name="Qwen3-4B",
        repository="Qwen/Qwen3-4B-GGUF",
        revision="revision-1",
        filename="Qwen3-4B-Q4_K_M.gguf",
        sha256="a" * 64,
        quantization="Q4_K_M",
        license_name="Apache-2.0",
    )
    payloads: list[dict[str, object]] = []

    def request(url: str, payload: dict[str, object]) -> dict[str, object]:
        payloads.append(payload)
        if url.endswith("/tokenize"):
            return {"tokens": [1, 2, 3]}
        return {
            "choices": [
                {"message": {"content": json.dumps(valid_analysis().model_dump(mode="json"))}}
            ]
        }

    candidate = LlamaCppCandidate(
        "http://127.0.0.1:8080",
        artifact,
        LlamaCppSettings(
            context_tokens=8,
            max_tokens=4,
            seed=42,
            temperature=0.2,
            gpu_layers=99,
            context_overhead_tokens=0,
        ),
        request=request,
    )

    output = candidate.analyze(PEDAGOGICAL_CORPUS[0].transcript)

    assert isinstance(output, CandidateOutput)
    assert output.payload == valid_analysis().model_dump(mode="json")
    response_format = payloads[-1]["response_format"]
    assert isinstance(response_format, dict)
    assert response_format["type"] == "json_schema"
    assert candidate.descriptor.configuration["model_sha256"] == "a" * 64


def test_context_limit_is_reported_without_truncating_input() -> None:
    artifact = ModelArtifact(
        "candidate", "repo", "revision", "model.gguf", "a" * 64, "Q4_K_M", "Apache-2.0"
    )

    def request(url: str, payload: dict[str, object]) -> dict[str, object]:
        assert url.endswith("/tokenize")
        return {"tokens": [1, 2, 3]}

    candidate = LlamaCppCandidate(
        "http://127.0.0.1:8080",
        artifact,
        LlamaCppSettings(
            context_tokens=6,
            max_tokens=4,
            seed=42,
            temperature=0.2,
            gpu_layers=0,
            context_overhead_tokens=0,
        ),
        request=request,
    )

    run = EvaluationRunner(memory_probe=lambda: None).run(candidate, PEDAGOGICAL_CORPUS[:1])

    assert run.cases[0].status is CaseStatus.CONTEXT_EXCEEDED
    assert run.cases[0].analysis is None


def test_qwen_evaluation_disables_thinking_in_the_llama_server_and_reported_configuration() -> None:
    artifact = ModelArtifact(
        "Qwen3-4B", "Qwen/Qwen3-4B-GGUF", "revision", "model.gguf", "a" * 64, "Q4_K_M", "Apache-2.0"
    )
    settings = LlamaCppSettings(
        context_tokens=4096,
        max_tokens=1024,
        seed=42,
        temperature=0.2,
        gpu_layers=99,
        disable_thinking=True,
    )
    candidate = LlamaCppCandidate("http://127.0.0.1:8080", artifact, settings)
    server = LlamaCppServer(Path("llama-server"), Path("model.gguf"), settings)

    assert candidate.descriptor.configuration["thinking_mode"] == "disabled"
    assert server.command[-2:] == ["--reasoning", "off"]
    # No host-memory prompt cache: it grows with every fragment until the worker runs out of
    # memory on a one-hour class (rehearsal of #121).
    cache = server.command.index("--cache-ram")
    assert server.command[cache + 1] == "0"


def test_prompt_profile_defines_categories_and_has_a_transcript_independent_fingerprint() -> None:
    prompt = render_prompt(PEDAGOGICAL_CORPUS[0].transcript)

    assert PROMPT_PROFILE_VERSION == "pedagogical-analysis-v4"
    assert all(category.value in prompt for category in AnalysisCategory)
    assert "ausencia de corrección" in prompt
    assert "toda corrección individual pertenece a esta categoría" in prompt
    assert "TRANSCRIPCIÓN" in prompt
    assert prompt_fingerprint() == prompt_fingerprint()
    assert prompt_fingerprint() != prompt_fingerprint(PEDAGOGICAL_INSTRUCTIONS + " changed")


def test_prompt_asks_for_spanish_explanations_with_quoted_terms() -> None:
    prompt = render_prompt(PEDAGOGICAL_CORPUS[0].transcript)

    assert "Redacta en castellano el resumen general y el contenido de cada elemento" in prompt
    assert "'based on current trends'" in prompt
    assert "entre comillas simples" in prompt
    assert "Solo en vocabulary el contenido puede ir en el idioma estudiado." in prompt
    assert "Escribe siempre en castellano" in SYSTEM_MESSAGE
    assert "solo el vocabulario puede ir en el idioma estudiado" in SYSTEM_MESSAGE


def test_prompt_expansion_keeps_the_previously_valid_cases_within_budget() -> None:
    artifact = ModelArtifact(
        "candidate", "repo", "revision", "model.gguf", "a" * 64, "Q4_K_M", "Apache-2.0"
    )

    def request(url: str, payload: dict[str, object]) -> dict[str, object]:
        if url.endswith("/tokenize"):
            content = str(payload["content"])
            return {"tokens": [1] * (2_561 if "long-input-segment" in content else 2_560)}
        return {
            "choices": [
                {"message": {"content": json.dumps(valid_analysis().model_dump(mode="json"))}}
            ]
        }

    candidate = LlamaCppCandidate(
        "http://127.0.0.1:8080",
        artifact,
        LlamaCppSettings(
            context_tokens=4_096,
            max_tokens=1_024,
            seed=42,
            temperature=0.2,
            gpu_layers=99,
            context_overhead_tokens=512,
        ),
        request=request,
    )

    run = EvaluationRunner(memory_probe=lambda: None).run(candidate)

    assert [case.status for case in run.cases] == [
        CaseStatus.VALID,
        CaseStatus.VALID,
        CaseStatus.VALID,
        CaseStatus.VALID,
        CaseStatus.CONTEXT_EXCEEDED,
    ]


def test_server_reports_a_port_conflict_without_leaking_stderr_and_cleans_up() -> None:
    class FailedProcess:
        def __init__(self) -> None:
            self.stderr = StringIO("bind: Address already in use: synthetic transcript text\\n")
            self.terminated = False

        def poll(self) -> int:
            return 1

        def terminate(self) -> None:
            self.terminated = True

        def wait(self, timeout: int) -> int:
            return 1

        def kill(self) -> None:
            self.terminated = True

    process = FailedProcess()
    settings = LlamaCppSettings(4096, 1024, 42, 0.2, 99)
    server = LlamaCppServer(
        Path("llama-server"),
        Path("model.gguf"),
        settings,
        popen=lambda *args, **kwargs: process,  # type: ignore[arg-type]
    )

    with pytest.raises(RuntimeError, match="port 8080 is already in use") as error:
        server.__enter__()

    assert "synthetic transcript text" not in str(error.value)
    assert server._process is None


def test_server_context_rejection_is_reported_as_context_exceeded() -> None:
    artifact = ModelArtifact(
        "candidate", "repo", "revision", "model.gguf", "a" * 64, "Q4_K_M", "Apache-2.0"
    )

    def request(url: str, payload: dict[str, object]) -> dict[str, object]:
        if url.endswith("/tokenize"):
            return {"tokens": [1]}
        raise RuntimeError("context size exceeded")

    candidate = LlamaCppCandidate(
        "http://127.0.0.1:8080",
        artifact,
        LlamaCppSettings(
            context_tokens=8,
            max_tokens=4,
            seed=42,
            temperature=0.2,
            gpu_layers=0,
            context_overhead_tokens=0,
        ),
        request=request,
    )

    run = EvaluationRunner(memory_probe=lambda: None).run(candidate, PEDAGOGICAL_CORPUS[:1])

    assert run.cases[0].status is CaseStatus.CONTEXT_EXCEEDED


def test_reports_keep_synthetic_raw_responses_outside_git(tmp_path: Path) -> None:
    class RawInvalidCandidate:
        descriptor = CandidateDescriptor("raw-double", "revision-1", {}, "test_double")

        def analyze(self, transcript: Transcript) -> object:
            return CandidateOutput({"unexpected": True}, '{"unexpected":true}')

    run = EvaluationRunner(memory_probe=lambda: None).run(
        RawInvalidCandidate(), PEDAGOGICAL_CORPUS[:1]
    )
    report, responses, markdown = write_reports(
        (run,),
        tmp_path / "external-reports",
        execution_metadata={"mode": "test"},
        limitations=("Synthetic-only test.",),
    )

    report_data = json.loads(report.read_text(encoding="utf-8"))
    assert report_data["runs"][0]["cases"][0]["analysis_valid"] is False
    assert (
        json.loads(responses.read_text(encoding="utf-8"))["runs"][0]["cases"][0]["raw_response"]
        == '{"unexpected":true}'
    )
    assert "Limitaciones" in markdown.read_text(encoding="utf-8")


def test_reports_reject_an_output_directory_inside_a_git_worktree(tmp_path: Path) -> None:
    candidate = StubCandidate(
        CandidateDescriptor("synthetic-double", "test-revision", {}, "test_double"),
        valid_analysis(),
    )
    run = EvaluationRunner().run(candidate, PEDAGOGICAL_CORPUS[:1])
    (tmp_path / ".git").mkdir()

    with pytest.raises(ValueError, match="outside a Git worktree"):
        write_reports(
            (run,),
            tmp_path / "reports",
            execution_metadata={},
            limitations=(),
        )


def test_evaluation_script_is_invokable_from_the_backend_directory() -> None:
    backend = Path(__file__).resolve().parents[1]
    script = backend / "scripts" / "evaluate-pedagogical-model.py"

    completed = subprocess.run(
        [sys.executable, str(script), "--help"],
        cwd=backend,
        capture_output=True,
        check=True,
        text=True,
    )

    assert "--model-sha256" in completed.stdout
    assert "--disable-thinking" in completed.stdout
    assert "--port" in completed.stdout
