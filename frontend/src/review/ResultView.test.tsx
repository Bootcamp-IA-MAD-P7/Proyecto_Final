import { focusManager, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { App } from "../App";
import { AuthProvider, demoUsers, type DemoUser } from "../auth";
import { approvedClassId, automaticClassId, reviewClassId, reviewMocks } from "../mocks/handlers";
import { server } from "../mocks/server";
import { formatDateTime } from "../presentation";

const apiUrl = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
const [teacher, student] = demoUsers;

function renderResult(user: DemoUser, classId = reviewClassId) {
  return render(<QueryClientProvider client={new QueryClient()}><MemoryRouter initialEntries={[`/classes/${classId}/result`]}><AuthProvider initialToken={`synthetic-${user.id}`} initialUser={user}><App /></AuthProvider></MemoryRouter></QueryClientProvider>);
}

async function openEditor() {
  renderResult(teacher);
  fireEvent.click(await screen.findByRole("button", { name: "Corregir el resultado" }));
  return screen.getByRole("form", { name: "Corrección del resultado" });
}

function save() { fireEvent.click(screen.getByRole("button", { name: "Guardar la corrección" })); }

describe("teacher review of an unpublished result", () => {
  it("shows the review state and the local date and time it will be published", async () => {
    renderResult(teacher);
    expect(await screen.findByRole("status")).toHaveTextContent("Pendiente de revisión");
    expect(screen.getByText(formatDateTime("2026-12-11T10:00:00Z"))).toBeVisible();
    expect(screen.getByText(/se publicará automáticamente/i)).toBeVisible();
    expect(screen.getByRole("region", { name: "Transcripción" })).toHaveAttribute("tabindex", "0");
    expect(screen.getByRole("region", { name: "Repaso pedagógico" })).toHaveAttribute("tabindex", "0");
  });

  it("saves a corrected summary and item and shows the version answered by the API", async () => {
    await openEditor();
    fireEvent.change(screen.getByLabelText("Resumen de la clase"), { target: { value: "Resumen corregido por la docente." } });
    fireEvent.change(screen.getByLabelText("Elemento 1"), { target: { value: "Saludos formales e informales." } });
    fireEvent.change(screen.getByLabelText("Categoría del elemento 2"), { target: { value: "key_concepts" } });
    save();
    expect(await screen.findByText(/corrección guardada como versión 2/i)).toBeVisible();
    expect(screen.getByText("Resultado pendiente de revisión · v2")).toBeVisible();
    expect(screen.getAllByRole("status")[0]).toHaveTextContent("En revisión");
    expect(screen.getByText("Resumen corregido por la docente.")).toBeVisible();
    expect(within(screen.getByRole("region", { name: "Explicaciones o conceptos clave" })).getByText(/uso de preguntas cortas/i)).toBeVisible();
    expect(reviewMocks.get(reviewClassId)!.result_version).toBe(2);
  });

  it("adds and deletes items of the review", async () => {
    await openEditor();
    fireEvent.click(screen.getByRole("button", { name: "Borrar el elemento 1" }));
    fireEvent.click(screen.getByRole("button", { name: "Añadir un elemento" }));
    const added = screen.getByLabelText("Elemento 6");
    fireEvent.change(added, { target: { value: "Una despedida nueva." } });
    fireEvent.change(screen.getByLabelText("Categoría del elemento 6"), { target: { value: "resolved_questions" } });
    save();
    expect(await screen.findByText(/corrección guardada/i)).toBeVisible();
    const items = reviewMocks.get(reviewClassId)!.analysis.items;
    expect(items.map((item) => item.item_id)).not.toContain("item-vocabulary");
    expect(items.at(-1)).toMatchObject({ category: "resolved_questions", content: "Una despedida nueva." });
  });

  it("does not send an empty item or a correction without changes", async () => {
    let requests = 0;
    server.events.on("request:start", ({ request }) => { if (request.method === "PATCH") requests += 1; });
    await openEditor();
    save();
    expect(await screen.findByText("No hay cambios que guardar.")).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: "Añadir un elemento" }));
    save();
    expect(await screen.findByText(/completa o borra los elementos/i)).toBeVisible();
    expect(requests).toBe(0);
    server.events.removeAllListeners();
  });

  it("edits the text of an intervention and names the voice assigned to a participant", async () => {
    await openEditor();
    fireEvent.change(screen.getByLabelText(/Hablante 2 · 00:02/), { target: { value: "Buenos días, clase." } });
    fireEvent.change(screen.getByLabelText("Hablante 1"), { target: { value: "demo-teacher" } });
    fireEvent.change(screen.getByLabelText("Hablante 2"), { target: { value: "demo-student-02" } });
    expect(screen.getByLabelText(/Docente de prueba · 00:00/)).toBeVisible();
    save();
    expect(await screen.findByText(/corrección guardada/i)).toBeVisible();
    const transcript = screen.getByRole("region", { name: "Transcripción" });
    expect(within(transcript).getByText("Docente de prueba")).toBeVisible();
    // Without a name, the identifier of the participant replaces the label of the voice.
    expect(within(transcript).getByText("demo-student-02")).toBeVisible();
    expect(within(transcript).queryByText(/Hablante/)).not.toBeInTheDocument();
    expect(within(transcript).getByText("Buenos días, clase.")).toBeVisible();
  });

  it("warns of a version conflict without overwriting and loads the current version", async () => {
    await openEditor();
    fireEvent.change(screen.getByLabelText("Resumen de la clase"), { target: { value: "Mi corrección." } });
    reviewMocks.correctElsewhere(reviewClassId);
    save();
    expect(await screen.findByText(/el resultado ha cambiado/i)).toBeVisible();
    expect(screen.getByLabelText("Resumen de la clase")).toHaveValue("Mi corrección.");
    expect(screen.getByRole("button", { name: "Guardar la corrección" })).toBeDisabled();
    expect(reviewMocks.get(reviewClassId)!.analysis.general_summary).not.toBe("Mi corrección.");
    fireEvent.click(screen.getByRole("button", { name: "Cargar la versión vigente" }));
    expect(await screen.findByText("Resultado pendiente de revisión · v2")).toBeVisible();
    expect(screen.queryByRole("form", { name: "Corrección del resultado" })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Corregir el resultado" })).toBeEnabled();
    expect(document.querySelector(".review-status")).toHaveFocus();
  });

  it("shows a rejected correction and keeps what the teacher was editing", async () => {
    server.use(http.patch(`${apiUrl}/v1/classes/:classId/review`, () => HttpResponse.json({ error: { code: "invalid_review_changes", message: "Hay más voces que participantes", retryable: false }, request_id: "request-demo-422" }, { status: 422 })));
    await openEditor();
    fireEvent.change(screen.getByLabelText("Resumen de la clase"), { target: { value: "Mi corrección." } });
    save();
    expect(await screen.findByRole("alert")).toHaveTextContent("No se ha guardado la corrección: Hay más voces que participantes");
    expect(screen.getByLabelText("Resumen de la clase")).toHaveValue("Mi corrección.");
    expect(screen.getByRole("button", { name: "Guardar la corrección" })).toBeEnabled();
  });

  it("rejects a voice assigned to someone outside the class through the stateful mock", async () => {
    server.use(http.get(`${apiUrl}/v1/classes/:classId`, () => HttpResponse.json({ class_id: reviewClassId, job_id: "job-demo-01", external_class_id: "demo-class-01", submitted_at: "2026-12-10T09:00:00Z", job_state: "ready_for_review", result_version: 1, review: { status: "pending", review_due_at: "2026-12-11T10:00:00Z" }, publication: { status: "unpublished", result_version: null, published_at: null, mode: null }, participants: [{ participant_id: "someone-else", role: "student" }] })));
    await openEditor();
    fireEvent.change(screen.getByLabelText("Hablante 1"), { target: { value: "someone-else" } });
    save();
    expect(await screen.findByRole("alert")).toHaveTextContent(/no es de la clase/i);
    expect(screen.getByLabelText("Hablante 1")).toHaveValue("someone-else");
  });

  it("asks for confirmation and then shows the result as published and read-only", async () => {
    renderResult(teacher);
    fireEvent.click(await screen.findByRole("button", { name: "Aprobar resultado" }));
    expect(screen.getByRole("dialog", { name: "Confirmar publicación" })).toBeVisible();
    const confirm = screen.getByRole("button", { name: "Confirmar y publicar" });
    expect(confirm).toHaveFocus();
    fireEvent.click(screen.getByRole("button", { name: "Cancelar" }));
    expect(reviewMocks.get(reviewClassId)!.publication.status).toBe("unpublished");
    fireEvent.click(screen.getByRole("button", { name: "Aprobar resultado" }));
    fireEvent.click(screen.getByRole("button", { name: "Confirmar y publicar" }));
    expect(await screen.findByText("Resultado aprobado y publicado")).toBeVisible();
    expect(screen.getByRole("status")).toHaveTextContent("Resultado aprobado y publicado");
    expect(screen.queryByRole("button", { name: /aprobar resultado|corregir el resultado/i })).not.toBeInTheDocument();
    expect(reviewMocks.get(reviewClassId)!.publication).toMatchObject({ status: "published", mode: "teacher_approved" });
  });

  it("warns of a version conflict when approving", async () => {
    renderResult(teacher);
    fireEvent.click(await screen.findByRole("button", { name: "Aprobar resultado" }));
    reviewMocks.correctElsewhere(reviewClassId);
    fireEvent.click(screen.getByRole("button", { name: "Confirmar y publicar" }));
    expect(await screen.findByText(/el resultado ha cambiado/i)).toBeVisible();
    expect(reviewMocks.get(reviewClassId)!.publication.status).toBe("unpublished");
    expect(screen.getByRole("button", { name: "Aprobar resultado" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Cargar la versión vigente" })).toBeVisible();
  });

  it("keeps the version the teacher read when the result reloads while she edits", async () => {
    await openEditor();
    fireEvent.change(screen.getByLabelText("Resumen de la clase"), { target: { value: "Mi corrección." } });
    reviewMocks.correctElsewhere(reviewClassId);
    // Coming back to the tab refetches the result in the background.
    focusManager.setFocused(false);
    focusManager.setFocused(true);
    await waitFor(() => expect(screen.getByText("Resultado pendiente de revisión · v2")).toBeVisible());
    focusManager.setFocused(undefined);
    save();
    expect(await screen.findByText(/el resultado ha cambiado/i)).toBeVisible();
    expect(reviewMocks.get(reviewClassId)!.analysis.general_summary).not.toBe("Mi corrección.");
  });

  it("explains that the result was published while the teacher was editing", async () => {
    await openEditor();
    fireEvent.change(screen.getByLabelText("Resumen de la clase"), { target: { value: "Tarde." } });
    reviewMocks.publishAutomatically(reviewClassId);
    save();
    expect(await screen.findByText(/ya se ha publicado/i)).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: "Cargar la versión vigente" }));
    expect(await screen.findByText(/publicado automáticamente al vencer el plazo/i)).toBeVisible();
    expect(screen.queryByRole("button", { name: "Corregir el resultado" })).not.toBeInTheDocument();
  });
});

describe("published results", () => {
  it("says that a result was published when the deadline passed and keeps it read-only", async () => {
    renderResult(teacher, automaticClassId);
    expect(await screen.findByRole("status")).toHaveTextContent("Publicado automáticamente al vencer el plazo de revisión");
    expect(screen.queryByRole("button", { name: /aprobar resultado|corregir el resultado/i })).not.toBeInTheDocument();
  });

  it("shows a published result to a student read-only, with the assigned names", async () => {
    renderResult(student, approvedClassId);
    expect(await screen.findByRole("status")).toHaveTextContent("Resultado aprobado y publicado");
    expect(screen.getByText("Docente de prueba")).toBeVisible();
    expect(screen.queryByRole("button", { name: /aprobar|corregir|guardar/i })).not.toBeInTheDocument();
    expect(screen.queryByText(/pendiente de revisión|se publicará automáticamente/i)).not.toBeInTheDocument();
  });

  it("opens the result of a published job from its progress page", async () => {
    server.use(http.get(`${apiUrl}/v1/jobs/job-published`, () => HttpResponse.json({ class_id: approvedClassId, job_id: "job-published", state: "published", stage: null, attempt: 1, error: null })));
    render(<QueryClientProvider client={new QueryClient()}><MemoryRouter initialEntries={["/jobs/job-published"]}><AuthProvider initialToken="synthetic-demo-teacher" initialUser={teacher}><App /></AuthProvider></MemoryRouter></QueryClientProvider>);
    expect(await screen.findByRole("heading", { name: /repaso de la clase/i })).toBeVisible();
    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("Resultado aprobado y publicado"));
  });
});

describe("keyboard", () => {
  it("returns the focus to the control that opened the editor or the confirmation", async () => {
    await openEditor();
    fireEvent.click(screen.getByRole("button", { name: "Descartar los cambios" }));
    expect(screen.getByRole("button", { name: "Corregir el resultado" })).toHaveFocus();
    fireEvent.click(screen.getByRole("button", { name: "Aprobar resultado" }));
    fireEvent.click(screen.getByRole("button", { name: "Cancelar" }));
    expect(screen.getByRole("button", { name: "Aprobar resultado" })).toHaveFocus();
    fireEvent.click(screen.getByRole("button", { name: "Aprobar resultado" }));
    fireEvent.click(screen.getByRole("button", { name: "Confirmar y publicar" }));
    await waitFor(() => expect(screen.getByRole("status").closest(".review-status")).toHaveFocus());
  });

  it("moves the focus to the first field, to a new item and back to the add button", async () => {
    await openEditor();
    expect(screen.getByLabelText("Hablante 1")).toHaveFocus();
    fireEvent.click(screen.getByRole("button", { name: "Añadir un elemento" }));
    expect(screen.getByLabelText("Elemento 7")).toHaveFocus();
    fireEvent.click(screen.getByRole("button", { name: "Borrar el elemento 7" }));
    expect(screen.getByRole("button", { name: "Añadir un elemento" })).toHaveFocus();
  });

  it("labels every field and groups the voices and the items", async () => {
    const form = await openEditor();
    for (const control of within(form).getAllByRole("textbox")) expect(control).toHaveAccessibleName();
    for (const control of within(form).getAllByRole("combobox")) expect(control).toHaveAccessibleName();
    expect(within(form).getByRole("group", { name: "Voces de la clase" })).toBeVisible();
    expect(within(form).getByRole("group", { name: "Elementos del repaso" })).toBeVisible();
    expect(within(form).getByRole("group", { name: "Intervenciones" })).toBeVisible();
  });
});
