import { http, HttpResponse } from "msw";
import type { components } from "../api/schema";

const apiUrl = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
const accepted = { class_id: "class-demo-01", job_id: "job-demo-01", state: "queued" } as const;
export const allCategoriesResult = {
  schema_version: "0.2.0", class_id: "class-demo-01", result_version: 1,
  transcript: { speakers: [{ speaker_id: "speaker-01", participant_id: null }], segments: [{ segment_id: "segment-01", start_ms: 0, end_ms: 2000, speaker_id: "speaker-01", text: "Hoy practicamos saludos." }] },
  analysis: { general_summary: "La clase practicó estructuras para saludar y responder en una conversación breve.", items: [
    { item_id: "item-vocabulary", category: "vocabulary", content: "Saludos y despedidas para conversaciones cotidianas." },
    { item_id: "item-grammar", category: "grammar", content: "Uso de preguntas cortas con el verbo to be." },
    { item_id: "item-errors", category: "errors_corrections", content: "Se corrigió el orden de una pregunta de presentación." },
    { item_id: "item-successes", category: "reinforced_successes", content: "Se reforzó la pronunciación clara de los saludos." },
    { item_id: "item-concepts", category: "key_concepts", content: "Diferencia entre un saludo formal y uno informal." },
    { item_id: "item-questions", category: "resolved_questions", content: "Se resolvió cuándo usar good evening." }
  ] },
  review: { status: "pending", review_due_at: "2026-12-11T10:00:00Z" },
  publication: { status: "unpublished", result_version: null, published_at: null, mode: null }
} as const satisfies components["schemas"]["Result"];
export const partialCategoriesResult = {
  ...allCategoriesResult,
  analysis: {
    general_summary: "La clase practicó saludos y respuestas breves.",
    items: [
      { item_id: "partial-vocabulary", category: "vocabulary", content: "Saludos para iniciar una conversación." },
      { item_id: "partial-success", category: "reinforced_successes", content: "Se reforzó una respuesta fluida." }
    ]
  }
} as const satisfies components["schemas"]["Result"];
export const emptyCategoriesResult = {
  ...allCategoriesResult,
  analysis: { general_summary: "La sesión no aportó contenidos pedagógicos clasificables.", items: [] }
} as const satisfies components["schemas"]["Result"];
export const diarizedResult = {
  ...allCategoriesResult,
  transcript: { speakers: [{ speaker_id: "speaker-01", participant_id: null }, { speaker_id: "speaker-02", participant_id: null }], segments: [{ segment_id: "segment-01", start_ms: 62000, end_ms: 64000, speaker_id: "speaker-01", text: "Buenos" }, { segment_id: "segment-02", start_ms: 64000, end_ms: 66000, speaker_id: "speaker-01", text: "días." }, { segment_id: "segment-03", start_ms: 3723000, end_ms: 3725000, speaker_id: "speaker-02", text: "Hola." }] },
  analysis: { general_summary: "", items: [] }
} as const satisfies components["schemas"]["Result"];
export const noVoiceResult = { ...diarizedResult, transcript: { speakers: [], segments: [] }, analysis: { general_summary: "", items: [] } } as const satisfies components["schemas"]["Result"];

type Result = components["schemas"]["Result"];
type ErrorCode = components["schemas"]["ErrorCode"];

// Participants of the synthetic class: one without a name, to show its identifier instead.
export const classParticipants = [
  { participant_id: "demo-teacher", role: "teacher", display_name: "Docente de prueba" },
  { participant_id: "demo-student", role: "student", display_name: "Estudiante de prueba" },
  { participant_id: "demo-student-02", role: "student", display_name: null }
] as const satisfies components["schemas"]["Participant"][];

export const reviewClassId = "class-demo-01";
export const approvedClassId = "class-demo-approved";
export const automaticClassId = "class-demo-automatic";

const reviewableResult = {
  ...allCategoriesResult,
  schema_version: "0.3.0",
  transcript: {
    speakers: [{ speaker_id: "speaker-01", participant_id: null }, { speaker_id: "speaker-02", participant_id: null }],
    segments: [
      { segment_id: "segment-01", start_ms: 0, end_ms: 2000, speaker_id: "speaker-01", text: "Hoy practicamos saludos." },
      { segment_id: "segment-02", start_ms: 2000, end_ms: 4000, speaker_id: "speaker-02", text: "Buenos días a todos." }
    ]
  }
} as const satisfies Result;

export const teacherPublishedResult = {
  ...reviewableResult, class_id: approvedClassId, result_version: 2,
  transcript: { ...reviewableResult.transcript, speakers: [{ speaker_id: "speaker-01", participant_id: "demo-teacher" }, { speaker_id: "speaker-02", participant_id: "demo-student-02" }] },
  review: { status: "approved", review_due_at: "2026-12-11T10:00:00Z" },
  publication: { status: "published", result_version: 2, published_at: "2026-12-10T12:00:00Z", mode: "teacher_approved" }
} as const satisfies Result;

export const automaticPublishedResult = {
  ...reviewableResult, class_id: automaticClassId,
  review: { status: "pending", review_due_at: "2026-12-11T10:00:00Z" },
  publication: { status: "published", result_version: 1, published_at: "2026-12-11T10:00:00Z", mode: "automatic" }
} as const satisfies Result;

/**
 * Results of the synthetic classes, with versions: the correction and the approval change them as
 * the API would (contract 0.3.0), so the tests can see versions, conflicts and publications.
 */
const reviewResults = new Map<string, Result>();

export function resetReviewMocks() {
  reviewResults.clear();
  for (const result of [reviewableResult, teacherPublishedResult, automaticPublishedResult]) reviewResults.set(result.class_id, structuredClone(result) as Result);
}
resetReviewMocks();

/** The current version of a synthetic result, as another session or the deadline left it. */
export const reviewMocks = {
  get: (classId: string) => reviewResults.get(classId),
  /** Another correction saved elsewhere: the version read by the page is no longer current. */
  correctElsewhere(classId: string) {
    const result = reviewResults.get(classId)!;
    reviewResults.set(classId, { ...result, result_version: result.result_version + 1, review: { ...result.review, status: "in_review" } });
  },
  /** The review deadline passed: the current version is published with the automatic mode. */
  publishAutomatically(classId: string) {
    const result = reviewResults.get(classId)!;
    reviewResults.set(classId, { ...result, publication: { status: "published", result_version: result.result_version, published_at: result.review.review_due_at, mode: "automatic" } });
  }
};

const fail = (status: 403 | 404 | 409 | 422, code: ErrorCode, message: string) =>
  HttpResponse.json({ error: { code, message, retryable: false }, request_id: `request-demo-${code}` }, { status });

const teacherToken = "Bearer synthetic-demo-teacher";
const serviceToken = "Bearer synthetic-coteach-service";
const studentSubjects: Record<string, string> = {
  "Bearer synthetic-demo-student": "demo-student",
  "Bearer synthetic-demo-other-student": "demo-other-student"
};
const notAvailable = () => fail(404, "resource_not_available", "El recurso no está disponible");

/** Every synthetic reviewed result belongs to the participants declared for its class. */
function isParticipant(classId: string, subject: string) {
  return reviewResults.has(classId) && classParticipants.some((participant) => participant.participant_id === subject);
}

/** The result a caller can see: the teacher any of them, a participant only once published (spec api-access). */
function visibleResult(request: Request, classId: string) {
  const result = reviewResults.get(classId);
  if (!result) return undefined;
  const authorization = request.headers.get("authorization") ?? "";
  if (authorization === teacherToken) return result;
  if (result.publication.status === "published" && isParticipant(classId, studentSubjects[authorization] ?? "")) return result;
  return undefined;
}

/** Class rules of the correction (contract, «Reglas de la clase»), checked on the resulting transcript. */
function reviewRuleError(result: Result, changes: components["schemas"]["ReviewChanges"]) {
  const transcript = changes.transcript ?? result.transcript;
  const speakers = new Set(transcript.speakers.map((speaker) => speaker.speaker_id));
  const participants = new Set<string>(classParticipants.map((participant) => participant.participant_id));
  const assigned = (changes.speaker_assignments ?? []).map((assignment) => assignment.speaker_id);
  if (new Set(assigned).size !== assigned.length) return "Una voz se asigna dos veces";
  for (const assignment of changes.speaker_assignments ?? []) {
    if (!speakers.has(assignment.speaker_id)) return "La voz asignada no existe en la transcripción";
    if (assignment.participant_id && !participants.has(assignment.participant_id)) return "El participante asignado no es de la clase";
  }
  return null;
}

function applyChanges(result: Result, changes: components["schemas"]["ReviewChanges"]): Result {
  const transcript = changes.transcript ?? result.transcript;
  const assignments = new Map((changes.speaker_assignments ?? []).map((assignment) => [assignment.speaker_id, assignment.participant_id]));
  return {
    ...result,
    result_version: result.result_version + 1,
    transcript: { ...transcript, speakers: transcript.speakers.map((speaker) => assignments.has(speaker.speaker_id) ? { ...speaker, participant_id: assignments.get(speaker.speaker_id) ?? null } : speaker) },
    analysis: changes.analysis ?? result.analysis,
    review: { ...result.review, status: "in_review" }
  };
}

export const reviewHandlers = [
  http.get(`${apiUrl}/v1/classes/:classId/result`, ({ params, request }) => {
    const result = visibleResult(request, String(params.classId));
    return result ? HttpResponse.json(result) : notAvailable();
  }),
  http.get(`${apiUrl}/v1/classes/:classId`, ({ params, request }) => {
    const result = visibleResult(request, String(params.classId));
    if (!result) return notAvailable();
    return HttpResponse.json({
      class_id: result.class_id, job_id: `job-${result.class_id}`, external_class_id: "demo-class-01", submitted_at: "2026-12-10T09:00:00Z",
      job_state: result.publication.status === "published" ? "published" : "ready_for_review",
      result_version: result.result_version, review: result.review, publication: result.publication, participants: [...classParticipants]
    } satisfies components["schemas"]["ClassDetail"]);
  }),
  http.patch(`${apiUrl}/v1/classes/:classId/review`, async ({ params, request }) => {
    const result = visibleResult(request, String(params.classId));
    if (!result) return notAvailable();
    if (request.headers.get("authorization") !== teacherToken) return fail(403, "forbidden", "No tienes permiso para esta operación");
    const { expected_result_version, changes } = await request.json() as components["schemas"]["ReviewRequest"];
    if (changes.analysis?.items.some((item) => !item.content)) return fail(422, "invalid_request", "La petición no es válida");
    if (result.publication.status === "published") return fail(409, "result_already_published", "El resultado ya está publicado y no se puede corregir");
    if (expected_result_version !== result.result_version) return fail(409, "result_version_conflict", "La versión del resultado ha cambiado");
    const rule = reviewRuleError(result, changes);
    if (rule) return fail(422, "invalid_review_changes", rule);
    const corrected = applyChanges(result, changes);
    reviewResults.set(result.class_id, corrected);
    return HttpResponse.json(corrected);
  }),
  http.post(`${apiUrl}/v1/classes/:classId/approve`, async ({ params, request }) => {
    const result = visibleResult(request, String(params.classId));
    if (!result) return notAvailable();
    if (request.headers.get("authorization") !== teacherToken) return fail(403, "forbidden", "No tienes permiso para esta operación");
    const { expected_result_version } = await request.json() as components["schemas"]["ApproveRequest"];
    // Approving the published version again returns that same publication (idempotent).
    if (result.publication.status === "published" && result.publication.result_version === expected_result_version) return HttpResponse.json({ class_id: result.class_id, publication: result.publication });
    if (expected_result_version !== result.result_version) return fail(409, "result_version_conflict", "La versión del resultado ha cambiado");
    const publication = { status: "published", result_version: result.result_version, published_at: "2026-12-10T12:00:00Z", mode: "teacher_approved" } as const;
    reviewResults.set(result.class_id, { ...result, publication, review: { ...result.review, status: "approved" } });
    return HttpResponse.json({ class_id: result.class_id, publication } satisfies components["schemas"]["ApprovalResponse"]);
  })
];

type ClassSummary = components["schemas"]["ClassSummary"];
const unpublished = { status: "unpublished", result_version: null, published_at: null, mode: null } as const;
const synthetic = (id: string, submittedAt: string) => ({ class_id: `class-demo-${id}`, job_id: `job-demo-${id}`, external_class_id: `demo-class-${id}`, submitted_at: submittedAt });
const withoutResult = { result_version: null, review: null, publication: null } as const;
/** Summary of a synthetic class with a result, from that result, so the list opens what it describes. */
const summaryOf = (result: Result, submittedAt: string): ClassSummary => ({
  ...synthetic(result.class_id.replace("class-demo-", ""), submittedAt),
  job_state: result.publication.status === "published" ? "published" : "ready_for_review",
  result_version: result.result_version, review: result.review, publication: result.publication
});
const publishedClasses = [summaryOf(teacherPublishedResult, "2026-12-09T10:00:00Z"), summaryOf(automaticPublishedResult, "2026-12-09T09:00:00Z")];

// Synthetic classes of GET /v1/classes, most recent first: the teacher sees one in each
// state and the student only the published ones (visibility rule of the API, ADR-0004).
export const teacherClasses = { classes: [
  { ...synthetic("08", "2026-12-10T11:00:00Z"), job_state: "transcribing", ...withoutResult },
  { ...synthetic("07", "2026-12-10T10:00:00Z"), job_state: "retry_wait", ...withoutResult },
  summaryOf(reviewableResult, "2026-12-10T09:30:00Z"),
  { ...synthetic("05", "2026-12-10T09:00:00Z"), job_state: "ready_for_review", result_version: 3, review: { status: "in_review", review_due_at: "2026-12-11T09:00:00Z" }, publication: unpublished },
  { ...synthetic("04", "2026-12-09T12:00:00Z"), job_state: "failed", ...withoutResult },
  ...publishedClasses,
  { ...synthetic("03", "2026-12-01T09:00:00Z"), job_state: "expired", ...withoutResult }
] } satisfies components["schemas"]["ClassList"];
export const studentClasses = { classes: publishedClasses } satisfies components["schemas"]["ClassList"];
export const emptyClassList = { classes: [] } satisfies components["schemas"]["ClassList"];

const reviewSubmissionTimes: Record<string, string> = {
  [reviewClassId]: "2026-12-10T09:30:00Z",
  [approvedClassId]: "2026-12-09T10:00:00Z",
  [automaticClassId]: "2026-12-09T09:00:00Z"
};

/**
 * Builds the synthetic list from the same state that review and approval mutate,
 * mirroring the server-side visibility rule of GET /v1/classes.
 */
function visibleClassList(authorization: string): components["schemas"]["ClassList"] | undefined {
  if (authorization === teacherToken || authorization === serviceToken) {
    return {
      classes: [
        { ...synthetic("08", "2026-12-10T11:00:00Z"), job_state: "transcribing", ...withoutResult },
        { ...synthetic("07", "2026-12-10T10:00:00Z"), job_state: "retry_wait", ...withoutResult },
        summaryOf(reviewResults.get(reviewClassId)!, reviewSubmissionTimes[reviewClassId]),
        { ...synthetic("05", "2026-12-10T09:00:00Z"), job_state: "ready_for_review", result_version: 3, review: { status: "in_review", review_due_at: "2026-12-11T09:00:00Z" }, publication: unpublished },
        { ...synthetic("04", "2026-12-09T12:00:00Z"), job_state: "failed", ...withoutResult },
        summaryOf(reviewResults.get(approvedClassId)!, reviewSubmissionTimes[approvedClassId]),
        summaryOf(reviewResults.get(automaticClassId)!, reviewSubmissionTimes[automaticClassId]),
        { ...synthetic("03", "2026-12-01T09:00:00Z"), job_state: "expired", ...withoutResult }
      ]
    };
  }

  const subject = studentSubjects[authorization];
  if (!subject) return undefined;
  return {
    classes: [...reviewResults.values()]
      .filter((result) => result.publication.status === "published" && isParticipant(result.class_id, subject))
      .map((result) => summaryOf(result, reviewSubmissionTimes[result.class_id]))
      .sort((left, right) => Date.parse(right.submitted_at) - Date.parse(left.submitted_at))
  };
}

let polls = 0;
const classSubmitters = new Set(["Bearer synthetic-demo-teacher", "Bearer synthetic-coteach-service"]);

// Reception errors and expired job of the contract v0.2. Tests activate them with
// server.use(): openapi-fetch serializes FormData as text in jsdom, so the handler
// cannot decide from the uploaded file name here.
const reject = (code: string, message: string, status: 413 | 415 | 422) =>
  HttpResponse.json({ error: { code, message, retryable: false }, request_id: "request-demo-reception" }, { status });

export const receptionRejections = ([
  { fileName: "audio-too-large.mp3", status: 413, code: "audio_too_large", message: "El archivo excede el límite configurado en el servicio" },
  { fileName: "audio-unsupported.wav", status: 415, code: "unsupported_audio", message: "Contenido no reconocido por el servicio" },
  { fileName: "audio-too-short.mp3", status: 422, code: "invalid_audio_duration", message: "Duración no válida según la API" }
] as const).map((rejection) => ({
  ...rejection,
  handler: http.post(`${apiUrl}/v1/classes`, () => reject(rejection.code, rejection.message, rejection.status))
}));

export const expiredJob = { ...accepted, job_id: "job-demo-expired", state: "expired", stage: null, attempt: 1, error: null } as const;
export const retryWaitJob = { ...accepted, job_id: "job-demo-retry", state: "retry_wait", stage: "transcribing", attempt: 2, error: { code: "processing_unavailable", message: "El servicio de transcripción no está disponible.", retryable: true } } as const;
export const failedJob = { ...accepted, job_id: "job-demo-failed", state: "failed", stage: "diarizing", attempt: 3, error: { code: "processing_failed", message: "No se pudo identificar las voces de la grabación.", retryable: false } } as const;
export const expiredJobHandler = http.get(`${apiUrl}/v1/jobs/job-demo-expired`, () => HttpResponse.json(expiredJob));
export const expiredSubmissionHandler = http.post(`${apiUrl}/v1/classes`, () => HttpResponse.json({ ...accepted, job_id: expiredJob.job_id }, { status: 202 }));
export const retryWaitJobHandler = http.get(`${apiUrl}/v1/jobs/job-demo-retry`, () => HttpResponse.json(retryWaitJob));

export const handlers = [
  // Test issuer (spec api-access): not part of the contract, so it has no generated types.
  http.post(`${apiUrl}/dev/token`, async ({ request }) => {
    const { user } = await request.json() as { user: string };
    const role = ({ "demo-teacher": "teacher", "demo-student": "student", "demo-other-student": "student", "coteach-service": "service" } as Record<string, string>)[user];
    if (!role) return HttpResponse.json({ error: { code: "resource_not_available", message: "Not available.", retryable: false }, request_id: "request-demo-06" }, { status: 404 });
    return HttpResponse.json({ access_token: `synthetic-${user}`, token_type: "bearer", expires_in: 3600, subject: user, role });
  }),
  http.post(`${apiUrl}/v1/classes`, ({ request }) => {
    if (!classSubmitters.has(request.headers.get("authorization") ?? "")) {
      return HttpResponse.json({ error: { code: "forbidden", message: "No tienes permiso para enviar una clase.", retryable: false }, request_id: "request-demo-04" }, { status: 403 });
    }
    polls = 0;
    return HttpResponse.json(accepted, { status: 202 });
  }),
  http.get(`${apiUrl}/v1/jobs/:jobId`, () => {
    polls += 1;
    return HttpResponse.json({ ...accepted, state: polls < 2 ? "analyzing" : "ready_for_review", stage: polls < 2 ? "analyzing" : null, attempt: 1, error: null });
  }),
  http.get(`${apiUrl}/v1/classes`, ({ request }) => {
    const list = visibleClassList(request.headers.get("authorization") ?? "");
    if (!list) return HttpResponse.json({ error: { code: "unauthenticated", message: "Authentication required.", retryable: false }, request_id: "request-demo-classes" }, { status: 401 });
    return HttpResponse.json(list);
  }),
  ...reviewHandlers
];
