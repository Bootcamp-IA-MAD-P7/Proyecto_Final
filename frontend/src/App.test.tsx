import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { MemoryRouter } from "react-router-dom";
import { expect, it, vi } from "vitest";
import { App } from "./App";
import { AuthProvider, demoUsers, type DemoUser } from "./auth";
import { allCategoriesResult, diarizedResult, emptyCategoriesResult, expiredJob, expiredSubmissionHandler, failedJob, noVoiceResult, partialCategoriesResult, receptionRejections, retryWaitJobHandler } from "./mocks/handlers";
import { server } from "./mocks/server";

const apiUrl = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
const publishedStudentResult = {
  schema_version: "0.1.0", class_id: "class-demo-01", result_version: 1,
  transcript: { speakers: [{ speaker_id: "speaker-01", participant_id: null }], segments: [{ segment_id: "segment-01", start_ms: 0, end_ms: 2000, speaker_id: "speaker-01", text: "Hoy practicamos saludos." }] },
  analysis: { general_summary: "La clase practica saludos.", items: [{ item_id: "item-01", category: "vocabulary", content: "Saludos" }] },
  review: { status: "pending", review_due_at: "2026-12-11T10:00:00Z" },
  publication: { status: "published", result_version: 1, published_at: "2026-12-10T12:00:00Z", mode: "teacher_approved" }
} as const;

function renderApp(initialEntries?: string[]) { const queryClient = new QueryClient(); const view = render(<QueryClientProvider client={queryClient}><MemoryRouter initialEntries={initialEntries}><AuthProvider><App /></AuthProvider></MemoryRouter></QueryClientProvider>); return { queryClient, ...view }; }

function renderAuthenticatedApp(user: DemoUser, initialEntries: string[], queryClient = new QueryClient()) { const view = render(<QueryClientProvider client={queryClient}><MemoryRouter initialEntries={initialEntries}><AuthProvider initialToken={`synthetic-${user.id}`} initialUser={user}><App /></AuthProvider></MemoryRouter></QueryClientProvider>); return { queryClient, ...view }; }

function signInAsDemoTeacher() { fireEvent.click(screen.getByRole("button", { name: /docente de prueba/i })); }

/** The teacher enters through "Mis clases" and opens the upload from its action. */
async function signInAndOpenUpload() {
  signInAsDemoTeacher();
  await screen.findByRole("heading", { name: /buenos días/i });
  fireEvent.click(screen.getByRole("link", { name: "Mis clases" }));
  fireEvent.click(await screen.findByRole("link", { name: /subir una grabación/i }));
}

function uploadNamedAudio(name: string) {
  fireEvent.change(screen.getByLabelText("Audio"), { target: { files: [new File(["audio"], name, { type: "audio/mpeg" })] } });
  fireEvent.submit(screen.getByRole("button", { name: /enviar a procesar/i }).closest("form")!);
}

it.each([["true", 1], ["false", 0]])("warns before an upload only when the processing is simulated (%s)", async (simulated, notices) => {
  vi.stubEnv("VITE_SIMULATED_PROCESSING", simulated);
  try {
    renderAuthenticatedApp(demoUsers[0], ["/upload"]);
    expect(await screen.findByRole("heading", { name: /sube una grabación/i })).toBeInTheDocument();
    expect(screen.queryAllByText(/esta demo simula el procesamiento/i)).toHaveLength(notices);
    // The demo runs no maintenance, so it must not promise a deletion by deadline.
    expect(screen.queryAllByText(/plazo/i)).toHaveLength(notices ? 0 : 2);
  } finally {
    vi.unstubAllEnvs();
  }
});

it("runs the synthetic teacher flow with MSW", async () => {
  renderApp();
  expect(screen.queryByText(/la autorización siempre corresponde a la API/i)).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /docente de prueba/i }));
  expect(await screen.findByRole("heading", { name: /buenos días/i })).toBeInTheDocument();
  fireEvent.click(screen.getByRole("link", { name: "Mis clases" }));
  fireEvent.click(screen.getByRole("link", { name: /subir una grabación/i }));
  expect(await screen.findByRole("heading", { name: /sube una grabación/i })).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Audio"), { target: { files: [new File(["audio"], "class.mp3", { type: "audio/mpeg" })] } });
  fireEvent.submit(screen.getByRole("button", { name: /enviar a procesar/i }).closest("form")!);
  await waitFor(() => expect(screen.getByRole("heading", { name: /repaso de la clase/i })).toBeInTheDocument(), { timeout: 3000 });
  expect(screen.getByRole("heading", { name: "Transcripción" })).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Repaso pedagógico" })).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /aprobar resultado/i }));
  fireEvent.click(screen.getByRole("button", { name: /confirmar y publicar/i }));
  await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent(/resultado aprobado/i));
});

it("keeps the upload form out of the student landing page", async () => {
  renderApp();
  fireEvent.click(screen.getByRole("button", { name: /estudiante de prueba/i }));
  expect(await screen.findByRole("heading", { name: /hola,/i })).toBeInTheDocument();
  expect(screen.queryByLabelText("Audio")).not.toBeInTheDocument();
  expect(screen.getByRole("link", { name: "CoTeach-AI" })).toHaveAttribute("href", "/");
});

it("shows the empty learning space to a student who takes part in no class", async () => {
  renderApp();
  fireEvent.click(screen.getByRole("button", { name: /estudiante de otra clase/i }));
  expect(await screen.findByText(/todavía no tienes clases publicadas/i)).toBeInTheDocument();
  expect(screen.queryByRole("link", { name: /abrir resultado/i })).not.toBeInTheDocument();
});

it("does not query results from the student landing page", async () => {
  let resultRequests = 0;
  server.use(http.get(`${apiUrl}/v1/classes/:classId/result`, () => {
    resultRequests += 1;
    return HttpResponse.json(publishedStudentResult);
  }));
  renderApp();
  fireEvent.click(screen.getByRole("button", { name: /estudiante de prueba/i }));
  expect(await screen.findByRole("heading", { name: /hola,/i })).toBeInTheDocument();
  await new Promise((resolve) => setTimeout(resolve, 20));
  expect(resultRequests).toBe(0);
});

it("does not query a result when the route has no authenticated session", async () => {
  let resultRequests = 0;
  server.use(http.get(`${apiUrl}/v1/classes/:classId/result`, () => {
    resultRequests += 1;
    return HttpResponse.json(publishedStudentResult);
  }));
  renderApp(["/classes/class-demo-01/result"]);
  expect(await screen.findByRole("heading", { name: /tu clase, lista para repasar/i })).toBeInTheDocument();
  await new Promise((resolve) => setTimeout(resolve, 20));
  expect(resultRequests).toBe(0);
});

it("redirects a student away from the direct upload route", async () => {
  renderApp(["/upload"]);
  fireEvent.click(await screen.findByRole("button", { name: /estudiante de prueba/i }));
  expect(await screen.findByRole("heading", { name: /hola,/i })).toBeInTheDocument();
  expect(screen.queryByLabelText("Audio")).not.toBeInTheDocument();
});

it("keeps a published result route available when the API authorizes it to a student", async () => {
  server.use(http.get(`${apiUrl}/v1/classes/class-demo-01/result`, ({ request }) => {
    if (request.headers.get("authorization") !== "Bearer synthetic-demo-student") {
      return HttpResponse.json({ error: { code: "forbidden", message: "Forbidden", retryable: false }, request_id: "request-demo-student-result" }, { status: 403 });
    }
    return HttpResponse.json(publishedStudentResult);
  }));
  renderAuthenticatedApp(demoUsers[1], ["/classes/class-demo-01/result"]);
  expect(await screen.findByRole("heading", { name: /repaso de la clase/i })).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Vocabulario" })).toBeVisible();
  expect(screen.queryByRole("button", { name: /aprobar resultado/i })).not.toBeInTheDocument();
});

it("confirms a published result without offering a redundant approval", async () => {
  server.use(http.get(`${apiUrl}/v1/classes/class-demo-01/result`, () => HttpResponse.json(publishedStudentResult)));
  renderAuthenticatedApp(demoUsers[0], ["/classes/class-demo-01/result"]);
  expect(await screen.findByRole("status")).toHaveTextContent(/resultado aprobado y publicado/i);
  expect(screen.queryByRole("button", { name: /aprobar resultado/i })).not.toBeInTheDocument();
});

it("isolates result data when switching from teacher to student", async () => {
  const authorizations: string[] = [];
  server.use(http.get(`${apiUrl}/v1/classes/class-demo-01/result`, ({ request }) => {
    authorizations.push(request.headers.get("authorization") ?? "");
    return HttpResponse.json(publishedStudentResult);
  }));
  const teacher = renderAuthenticatedApp(demoUsers[0], ["/classes/class-demo-01/result"]);
  expect(await screen.findByRole("heading", { name: /repaso de la clase/i })).toBeInTheDocument();
  expect(teacher.queryClient.getQueryData(["result", "demo-teacher", "class-demo-01"])).toBeDefined();
  fireEvent.click(screen.getByRole("button", { name: "Salir" }));
  expect(await screen.findByRole("heading", { name: /tu clase, lista para repasar/i })).toBeInTheDocument();
  await waitFor(() => expect(teacher.queryClient.getQueryData(["result", "demo-teacher", "class-demo-01"])).toBeUndefined());
  fireEvent.click(screen.getByRole("button", { name: /estudiante de prueba/i }));
  expect(await screen.findByRole("heading", { name: /hola,/i })).toBeInTheDocument();
  expect(authorizations).toEqual(["Bearer synthetic-demo-teacher"]);
  teacher.unmount();
  renderAuthenticatedApp(demoUsers[1], ["/classes/class-demo-01/result"], teacher.queryClient);
  expect(await screen.findByRole("heading", { name: /repaso de la clase/i })).toBeInTheDocument();
  expect(authorizations).toEqual(["Bearer synthetic-demo-teacher", "Bearer synthetic-demo-student"]);
});

it("shows each processing stage only once", async () => {
  server.use(http.get(`${apiUrl}/v1/jobs/job-stage-test`, () => HttpResponse.json({ class_id: "class-demo-01", job_id: "job-stage-test", state: "analyzing", stage: "transcribing", attempt: 1, error: null })));
  renderAuthenticatedApp(demoUsers[0], ["/jobs/job-stage-test"]);
  expect(await screen.findByText("Transcribiendo")).toBeVisible();
  expect(screen.getAllByText("Transcribiendo")).toHaveLength(1);
});

it("uses text and SVG icons to distinguish completed, current and pending processing stages", async () => {
  server.use(http.get(apiUrl + "/v1/jobs/job-stage-steps", () => HttpResponse.json({ class_id: "class-demo-01", job_id: "job-stage-steps", state: "transcribing", stage: "transcribing", attempt: 1, error: null })));
  renderAuthenticatedApp(demoUsers[0], ["/jobs/job-stage-steps"]);
  expect(await screen.findByText("Recepción completada")).toBeVisible();
  expect(await screen.findByText("Etapa actual · progreso indeterminado.")).toBeVisible();
  expect(screen.getAllByText("Pendiente de las etapas anteriores.")).toHaveLength(2);
  expect(screen.getAllByText("Transcribiendo")).toHaveLength(1);
  expect(screen.queryByText(/^\d+%$/)).not.toBeInTheDocument();
});

it("keeps every processing stage pending while the job is still queued", async () => {
  server.use(http.get(apiUrl + "/v1/jobs/job-queued", () => HttpResponse.json({ class_id: "class-demo-01", job_id: "job-queued", state: "queued", stage: null, attempt: 1, error: null })));
  renderAuthenticatedApp(demoUsers[0], ["/jobs/job-queued"]);
  expect(await screen.findByText("En cola")).toBeVisible();
  expect(screen.queryByText("Etapa actual · progreso indeterminado.")).not.toBeInTheDocument();
  expect(screen.getAllByText("Pendiente de las etapas anteriores.")).toHaveLength(4);
});

it("explains retry and failure states from the job response", async () => {
  server.use(retryWaitJobHandler);
  renderAuthenticatedApp(demoUsers[0], ["/jobs/job-demo-retry"]);
  expect(await screen.findByRole("heading", { name: /se reintentará/i })).toBeInTheDocument();
  expect(screen.getByText(/en espera de reintento/i)).toBeVisible();
  expect(screen.getByText(/intento 2. el servicio de transcripción no está disponible/i)).toBeVisible();
});

it("shows the failed job message from the API", async () => {
  server.use(http.get(`${apiUrl}/v1/jobs/job-demo-failed`, () => HttpResponse.json(failedJob)));
  renderAuthenticatedApp(demoUsers[0], ["/jobs/job-demo-failed"]);
  expect(await screen.findByRole("heading", { name: /no se pudo procesar/i })).toBeInTheDocument();
  expect(screen.getByRole("alert")).toHaveTextContent(/no se pudo identificar las voces/i);
});

it("shows empty transcript and analysis messages from synthetic results", async () => {
  server.use(http.get(`${apiUrl}/v1/classes/class-demo-01/result`, () => HttpResponse.json(noVoiceResult)));
  renderAuthenticatedApp(demoUsers[0], ["/classes/class-demo-01/result"]);
  expect(await screen.findByText(/no se ha detectado voz/i)).toBeVisible();
  expect(screen.getByText(/repaso pedagógico todavía no contiene elementos/i)).toBeVisible();
});

it("renders all six pedagogical categories from a synthetic contract result", async () => {
  server.use(http.get(`${apiUrl}/v1/classes/class-demo-01/result`, () => HttpResponse.json(allCategoriesResult)));
  renderAuthenticatedApp(demoUsers[0], ["/classes/class-demo-01/result"]);
  expect(await screen.findByRole("heading", { name: "Resumen de la clase" })).toBeVisible();
  for (const category of ["Vocabulario", "Gramática y construcciones", "Errores y correcciones", "Aciertos reforzados", "Explicaciones o conceptos clave", "Dudas resueltas"]) {
    expect(screen.getByRole("heading", { name: category })).toBeVisible();
  }
  expect(screen.getByText(/diferencia entre un saludo formal/i)).toBeVisible();
});

it("keeps empty categories visible when the API only returns some of them", async () => {
  server.use(http.get(`${apiUrl}/v1/classes/class-demo-01/result`, () => HttpResponse.json(partialCategoriesResult)));
  renderAuthenticatedApp(demoUsers[0], ["/classes/class-demo-01/result"]);
  expect(await screen.findByText("Saludos para iniciar una conversación.")).toBeVisible();
  expect(screen.getAllByText("Sin elementos identificados en esta categoría.")).toHaveLength(4);
});

it("shows a valid empty analysis without replacing result errors or controls", async () => {
  server.use(http.get(`${apiUrl}/v1/classes/class-demo-01/result`, () => HttpResponse.json(emptyCategoriesResult)));
  renderAuthenticatedApp(demoUsers[0], ["/classes/class-demo-01/result"]);
  expect(await screen.findByText("La sesión no aportó contenidos pedagógicos clasificables.")).toBeVisible();
  expect(screen.getAllByText("Sin elementos identificados en esta categoría.")).toHaveLength(6);
  expect(screen.getByRole("button", { name: /aprobar resultado/i })).toBeVisible();
});

it("renders the synthetic diarized result through the API contract", async () => {
  server.use(http.get(`${apiUrl}/v1/classes/class-demo-01/result`, () => HttpResponse.json(diarizedResult)));
  renderAuthenticatedApp(demoUsers[0], ["/classes/class-demo-01/result"]);
  expect(await screen.findByText("Hablante 1")).toBeVisible();
  expect(screen.getByText("Hablante 2")).toBeVisible();
});

it("signs in with a token of the test issuer and explains when the issuer is off", async () => {
  server.use(http.post(`${apiUrl}/dev/token`, () => HttpResponse.json({ error: { code: "resource_not_available", message: "Not available.", retryable: false }, request_id: "request-demo-05" }, { status: 404 })));
  renderApp();
  fireEvent.click(screen.getByRole("button", { name: /docente de prueba/i }));
  expect(await screen.findByRole("alert")).toHaveTextContent(/no se pudo entrar/i);
  expect(screen.queryByRole("heading", { name: /sube una grabación/i })).not.toBeInTheDocument();
});

it("keeps the existing entry and upload flow in labelled landmarks", async () => {
  renderApp();
  expect(screen.getByRole("main")).toBeInTheDocument();
  await signInAndOpenUpload();
  expect(await screen.findByRole("region", { name: /sube una grabación/i })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: /enviar a procesar/i })).toBeEnabled();
});

it("shows the existing upload route in the teacher navigation", async () => {
  renderApp();
  signInAsDemoTeacher();
  const navigation = await screen.findByRole("navigation", { name: "Navegación principal" });
  expect(navigation).toHaveTextContent("Espacio docente");
  expect(screen.getByRole("link", { name: "Subir grabación" })).toHaveAttribute("href", "/upload");
  expect(screen.getByText("Docente")).toBeVisible();
});

it("does not advertise the teacher upload action in the student navigation", async () => {
  renderApp();
  fireEvent.click(screen.getByRole("button", { name: /estudiante de prueba/i }));
  const navigation = await screen.findByRole("navigation", { name: "Navegación principal" });
  expect(navigation).toHaveTextContent("Espacio de aprendizaje");
  expect(screen.queryByRole("link", { name: "Subir grabación" })).not.toBeInTheDocument();
  expect(screen.getByText("Estudiante")).toBeVisible();
});

it("offers only the audio formats admitted by the contract in the file picker", async () => {
  renderApp();
  await signInAndOpenUpload();
  const input = (await screen.findByLabelText("Audio")) as HTMLInputElement;
  for (const extension of [".ogg", ".opus", ".webm", ".mkv", ".mp3", ".m4a", ".mp4", ".mov", ".3gp"]) {
    expect(input.accept).toContain(extension);
  }
});

const uiMessages: Record<string, RegExp> = {
  audio_too_large: /supera el tamaño permitido\. reduce el tamaño/i,
  unsupported_audio: /formato del audio no está admitido\. usa opus \(ogg, webm o matroska\), mp3 o aac \(m4a, mp4, mov o 3gp\)/i,
  invalid_audio_duration: /duración del audio está fuera de los límites permitidos/i
};

it.each(receptionRejections)("explains the reception error for $fileName", async ({ handler, code, message }) => {
  server.use(handler);
  renderApp();
  await signInAndOpenUpload();
  expect(await screen.findByRole("heading", { name: /sube una grabación/i })).toBeInTheDocument();
  uploadNamedAudio("class.mp3");
  const alert = await screen.findByRole("alert");
  expect(alert).toHaveTextContent(uiMessages[code]);
  expect(alert).not.toHaveTextContent(message);
  expect(screen.queryByRole("heading", { name: /repaso de la clase/i })).not.toBeInTheDocument();
});

it("explains that the audio is no longer available when the job expired", async () => {
  let jobPolls = 0;
  server.use(expiredSubmissionHandler, http.get(`${apiUrl}/v1/jobs/job-demo-expired`, () => {
    jobPolls += 1;
    return HttpResponse.json(expiredJob);
  }));
  renderApp();
  await signInAndOpenUpload();
  expect(await screen.findByRole("heading", { name: /sube una grabación/i })).toBeInTheDocument();
  uploadNamedAudio("class.mp3");
  expect(await screen.findByText(/el audio ya no está disponible/i, {}, { timeout: 3000 })).toBeInTheDocument();
  expect(screen.getByText(/no elimina un resultado pedagógico ya disponible/i)).toBeVisible();
  await new Promise((resolve) => setTimeout(resolve, 1800));
  expect(jobPolls).toBe(1);
  expect(screen.queryByRole("heading", { name: /repaso de la clase/i })).not.toBeInTheDocument();
});
