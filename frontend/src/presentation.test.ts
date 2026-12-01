import { expect, it } from "vitest";
import { describeClassStatus, formatAnalysisCategory, formatDateTime, formatProcessingStage, formatPublicationMode, formatReviewStatus, speakerLabels } from "./presentation";

it("localizes the processing stages returned by the API", () => {
  expect(formatProcessingStage("normalizing")).toBe("Preparando el audio");
  expect(formatProcessingStage("transcribing")).toBe("Transcribiendo");
  expect(formatProcessingStage("diarizing")).toBe("Identificando voces");
  expect(formatProcessingStage("analyzing")).toBe("Analizando el contenido");
  expect(formatProcessingStage(undefined)).toBe("En cola");
});

it("localizes pedagogical categories without changing API values", () => {
  expect(formatAnalysisCategory("vocabulary")).toBe("Vocabulario");
  expect(formatAnalysisCategory("grammar")).toBe("Gramática y construcciones");
  expect(formatAnalysisCategory("errors_corrections")).toBe("Errores y correcciones");
  expect(formatAnalysisCategory("reinforced_successes")).toBe("Aciertos reforzados");
  expect(formatAnalysisCategory("key_concepts")).toBe("Explicaciones o conceptos clave");
  expect(formatAnalysisCategory("resolved_questions")).toBe("Dudas resueltas");
});

it("localizes the review state and the publication mode", () => {
  expect(formatReviewStatus("pending")).toBe("Pendiente de revisión");
  expect(formatReviewStatus("in_review")).toBe("En revisión");
  expect(formatReviewStatus("approved")).toBe("Aprobado");
  expect(formatPublicationMode("teacher_approved")).toBe("Resultado aprobado y publicado");
  expect(formatPublicationMode("automatic")).toMatch(/al vencer el plazo/);
});

it("shows an instant of the API in the given local time zone", () => {
  // The separator between date and time depends on the ICU version of the runtime.
  expect(formatDateTime("2026-12-11T10:00:00Z", "Europe/Madrid")).toMatch(/^11 de diciembre de 2026\D+11:00$/);
  expect(formatDateTime("2026-12-11T10:00:00Z", "America/Bogota")).toMatch(/^11 de diciembre de 2026\D+5:00$/);
});

it("names each voice by its assigned participant, its identifier or its position", () => {
  const transcript = { speakers: [{ speaker_id: "s1", participant_id: "p1" }, { speaker_id: "s2", participant_id: "p2" }, { speaker_id: "s3", participant_id: null }], segments: [] };
  const labels = speakerLabels(transcript, [{ participant_id: "p1", role: "teacher", display_name: "Ana" }, { participant_id: "p2", role: "student" }]);
  expect([...labels.values()]).toEqual(["Ana", "p2", "Hablante 3"]);
});

it("describes the state of each class of the list as the API returns it", () => {
  const base = { result_version: null, review: null, publication: null } as const;
  const unpublished = { status: "unpublished", result_version: null, published_at: null, mode: null } as const;
  expect(describeClassStatus({ ...base, job_state: "queued" })).toEqual({ label: "En proceso", tone: "info" });
  expect(describeClassStatus({ ...base, job_state: "analyzing" })).toEqual({ label: "En proceso", tone: "info" });
  expect(describeClassStatus({ ...base, job_state: "retry_wait" })).toEqual({ label: "En espera de reintento", tone: "warning" });
  expect(describeClassStatus({ ...base, job_state: "failed" })).toEqual({ label: "Fallida", tone: "danger" });
  expect(describeClassStatus({ ...base, job_state: "expired" })).toEqual({ label: "Caducada", tone: "danger" });
  expect(describeClassStatus({ job_state: "ready_for_review", result_version: 1, review: { status: "pending", review_due_at: "2026-12-11T10:00:00Z" }, publication: unpublished })).toEqual({ label: "Pendiente de revisión", tone: "warning" });
  expect(describeClassStatus({ job_state: "ready_for_review", result_version: 2, review: { status: "in_review", review_due_at: "2026-12-11T10:00:00Z" }, publication: unpublished })).toEqual({ label: "En revisión", tone: "info" });
  expect(describeClassStatus({ job_state: "published", result_version: 1, review: { status: "pending", review_due_at: "2026-12-11T10:00:00Z" }, publication: { status: "published", result_version: 1, published_at: "2026-12-11T10:00:00Z", mode: "automatic" } })).toEqual({ label: "Publicada", tone: "success" });
});
