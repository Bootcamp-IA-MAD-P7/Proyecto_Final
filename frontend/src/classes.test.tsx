import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { MemoryRouter } from "react-router-dom";
import { expect, it } from "vitest";
import { App } from "./App";
import { AuthProvider, demoUsers, type DemoUser } from "./auth";
import { emptyClassList, teacherClasses } from "./mocks/handlers";
import { server } from "./mocks/server";
import { formatDateTime } from "./presentation";

// Spec frontend-experience, «Lista de clases según el rol» (story #105).
const apiUrl = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
const [teacher, student] = demoUsers;
const publishedResult = {
  schema_version: "0.3.0", class_id: "class-demo-02", result_version: 2,
  transcript: { speakers: [{ speaker_id: "speaker-01", participant_id: null }], segments: [{ segment_id: "segment-01", start_ms: 0, end_ms: 2000, speaker_id: "speaker-01", text: "Hoy practicamos saludos." }] },
  analysis: { general_summary: "La clase practicó saludos.", items: [{ item_id: "item-01", category: "vocabulary", content: "Saludos" }] },
  review: { status: "approved", review_due_at: "2026-12-09T09:30:00Z" },
  publication: { status: "published", result_version: 2, published_at: "2026-12-08T16:00:00Z", mode: "teacher_approved" }
} as const;

function renderApp(initialEntries: string[], user?: DemoUser, queryClient = new QueryClient()) {
  const view = render(<QueryClientProvider client={queryClient}><MemoryRouter initialEntries={initialEntries}><AuthProvider initialToken={user ? `synthetic-${user.id}` : null} initialUser={user ?? null}><App /></AuthProvider></MemoryRouter></QueryClientProvider>);
  return { queryClient, ...view };
}

async function classItems() {
  return within(await screen.findByRole("list", { name: /mis clases|tu espacio de aprendizaje/i })).getAllByRole("listitem");
}

function itemOf(externalClassId: string) {
  return screen.getByRole("heading", { name: `Clase ${externalClassId}` }).closest("li")!;
}

it("lands the teacher on her classes with the upload action", async () => {
  renderApp(["/"]);
  fireEvent.click(screen.getByRole("button", { name: /docente de prueba/i }));
  expect(await screen.findByRole("heading", { level: 1, name: "Mis clases" })).toBeInTheDocument();
  expect(screen.getByRole("link", { name: /subir una grabación/i })).toHaveAttribute("href", "/upload");
});

it("shows each teacher class with its localized state, from most recent to oldest", async () => {
  renderApp(["/classes"], teacher);
  const items = await classItems();
  expect(items.map((item) => within(item).getByRole("heading").textContent)).toEqual(teacherClasses.classes.map(({ external_class_id }) => `Clase ${external_class_id}`));
  expect(items.map((item) => item.querySelector("h2 + span")?.textContent?.slice(1))).toEqual(["En proceso", "En espera de reintento", "Pendiente de revisión", "En revisión", "Fallida", "Caducada", "Publicada", "Publicada"]);
});

it("tells the teacher when each unpublished result will be published", async () => {
  renderApp(["/classes"], teacher);
  await classItems();
  expect(itemOf("demo-class-06")).toHaveTextContent(`Se publicará el ${formatDateTime("2026-12-11T10:00:00Z")} si no la apruebas antes.`);
  expect(itemOf("demo-class-05")).toHaveTextContent(`Se publicará el ${formatDateTime("2026-12-11T09:00:00Z")}`);
  expect(within(itemOf("demo-class-06")).getByText(formatDateTime("2026-12-11T10:00:00Z"))).toHaveAttribute("dateTime", "2026-12-11T10:00:00Z");
  expect(itemOf("demo-class-02")).toHaveTextContent(`Aprobada y publicada el ${formatDateTime("2026-12-08T16:00:00Z")}.`);
  expect(itemOf("demo-class-01")).toHaveTextContent(`Publicada al vencer el plazo de revisión, el ${formatDateTime("2026-12-08T09:30:00Z")}.`);
  expect(itemOf("demo-class-07")).toHaveTextContent(/se reintentará automáticamente/i);
  expect(itemOf("demo-class-04")).toHaveTextContent(/no se pudo procesar la grabación/i);
  expect(itemOf("demo-class-03")).toHaveTextContent(/el audio ya no está disponible/i);
});

it("opens the progress of a class without result and the result of the others", async () => {
  renderApp(["/classes"], teacher);
  await classItems();
  for (const id of ["08", "07", "04", "03"]) {
    expect(screen.getByRole("link", { name: `Ver progreso de la clase demo-class-${id}` })).toHaveAttribute("href", `/jobs/job-demo-${id}`);
  }
  for (const id of ["06", "05", "02", "01"]) {
    expect(screen.getByRole("link", { name: `Abrir resultado de la clase demo-class-${id}` })).toHaveAttribute("href", `/classes/class-demo-${id}/result`);
  }
  fireEvent.click(screen.getByRole("link", { name: "Ver progreso de la clase demo-class-08" }));
  expect(await screen.findByRole("heading", { name: /preparando el repaso|repaso de la clase/i })).toBeInTheDocument();
});

it("opens a teacher class result from the list", async () => {
  renderApp(["/classes"], teacher);
  await classItems();
  fireEvent.click(screen.getByRole("link", { name: "Abrir resultado de la clase demo-class-06" }));
  expect(await screen.findByRole("heading", { name: /repaso de la clase/i })).toBeInTheDocument();
});

it("shows a clear empty state to a teacher without classes", async () => {
  server.use(http.get(`${apiUrl}/v1/classes`, () => HttpResponse.json(emptyClassList)));
  renderApp(["/classes"], teacher);
  expect(await screen.findByRole("region", { name: "Todavía no has subido ninguna clase" })).toBeInTheDocument();
  expect(screen.queryByRole("list", { name: /mis clases|tu espacio de aprendizaje/i })).not.toBeInTheDocument();
  expect(screen.getByRole("link", { name: /subir una grabación/i })).toBeInTheDocument();
});

it("explains when the class list cannot be loaded", async () => {
  server.use(http.get(`${apiUrl}/v1/classes`, () => HttpResponse.json({ error: { code: "internal_error", message: "Internal error.", retryable: true }, request_id: "request-demo-list" }, { status: 500 })));
  renderApp(["/classes"], teacher, new QueryClient({ defaultOptions: { queries: { retry: false } } }));
  expect(await screen.findByRole("alert")).toHaveTextContent(/no se pudieron cargar tus clases/i);
  expect(screen.queryByRole("list", { name: /mis clases|tu espacio de aprendizaje/i })).not.toBeInTheDocument();
});

it("shows the student her published classes and opens one only for reading", async () => {
  let resultRequests = 0;
  server.use(http.get(`${apiUrl}/v1/classes/:classId/result`, ({ request }) => {
    resultRequests += 1;
    expect(request.headers.get("authorization")).toBe("Bearer synthetic-demo-student");
    return HttpResponse.json(publishedResult);
  }));
  renderApp(["/"], student);
  expect(await screen.findByRole("heading", { level: 1, name: /tu espacio de aprendizaje/i })).toBeInTheDocument();
  const items = await classItems();
  expect(items).toHaveLength(2);
  expect(items.map((item) => item.querySelector("h2 + span")?.textContent?.slice(1))).toEqual(["Publicada", "Publicada"]);
  expect(itemOf("demo-class-02")).toHaveTextContent(`Publicada el ${formatDateTime("2026-12-08T16:00:00Z")}.`);
  expect(itemOf("demo-class-02")).not.toHaveTextContent(/aprobada/i);
  expect(screen.queryByRole("link", { name: /ver progreso/i })).not.toBeInTheDocument();
  expect(screen.queryByRole("link", { name: /subir/i })).not.toBeInTheDocument();
  await new Promise((resolve) => setTimeout(resolve, 20));
  expect(resultRequests).toBe(0);
  fireEvent.click(screen.getByRole("link", { name: "Abrir resultado de la clase demo-class-02" }));
  expect(await screen.findByRole("heading", { name: /repaso de la clase/i })).toBeInTheDocument();
  expect(resultRequests).toBe(1);
  expect(screen.queryByRole("button", { name: /aprobar/i })).not.toBeInTheDocument();
});

it("shows a clear empty state to a student without published classes", async () => {
  server.use(http.get(`${apiUrl}/v1/classes`, () => HttpResponse.json(emptyClassList)));
  renderApp(["/"], student);
  expect(await screen.findByRole("region", { name: "Todavía no tienes clases publicadas" })).toBeInTheDocument();
  expect(screen.queryByRole("list", { name: /mis clases|tu espacio de aprendizaje/i })).not.toBeInTheDocument();
});

it("offers each role only the routes that exist in its navigation", async () => {
  renderApp(["/classes"], teacher);
  let navigation = await screen.findByRole("navigation", { name: "Navegación principal" });
  expect(within(navigation).getAllByRole("link").map((link) => [link.textContent, link.getAttribute("href")])).toEqual([["Mis clases", "/classes"], ["Subir grabación", "/upload"]]);
  expect(within(navigation).getByRole("link", { name: "Mis clases" })).toHaveAttribute("aria-current", "page");
  fireEvent.click(screen.getByRole("button", { name: "Salir" }));
  fireEvent.click(await screen.findByRole("button", { name: /estudiante de prueba/i }));
  navigation = await screen.findByRole("navigation", { name: "Navegación principal" });
  expect(within(navigation).getAllByRole("link").map((link) => [link.textContent, link.getAttribute("href")])).toEqual([["Mis clases", "/"]]);
});

it("sends each role to its own entry", async () => {
  const first = renderApp(["/classes"], student);
  expect(await screen.findByRole("heading", { level: 1, name: /tu espacio de aprendizaje/i })).toBeInTheDocument();
  first.unmount();
  renderApp(["/"], teacher);
  expect(await screen.findByRole("heading", { level: 1, name: "Mis clases" })).toBeInTheDocument();
});

it("keeps the class list of each identity apart when the session changes", async () => {
  const authorizations: string[] = [];
  server.events.on("request:start", ({ request }) => { if (new URL(request.url).pathname === "/v1/classes") authorizations.push(request.headers.get("authorization") ?? ""); });
  try {
    const { queryClient } = renderApp(["/classes"], teacher);
    await classItems();
    expect(queryClient.getQueryData(["classes", "demo-teacher"])).toHaveLength(teacherClasses.classes.length);
    fireEvent.click(screen.getByRole("button", { name: "Salir" }));
    await waitFor(() => expect(queryClient.getQueryData(["classes", "demo-teacher"])).toBeUndefined());
    fireEvent.click(await screen.findByRole("button", { name: /estudiante de prueba/i }));
    expect(await classItems()).toHaveLength(2);
    expect(screen.queryByText("Clase demo-class-06")).not.toBeInTheDocument();
    expect(authorizations).toEqual(["Bearer synthetic-demo-teacher", "Bearer synthetic-demo-student"]);
  } finally {
    server.events.removeAllListeners();
  }
});

it("keeps the static state badges of the list out of live regions", async () => {
  renderApp(["/classes"], teacher);
  await classItems();
  expect(screen.queryAllByRole("status")).toHaveLength(0);
});

it("reaches every class action with the keyboard", async () => {
  renderApp(["/classes"], teacher);
  await classItems();
  for (const link of screen.getAllByRole("link", { name: /de la clase demo-class-/ })) {
    link.focus();
    expect(link).toHaveFocus();
    expect(link.tagName).toBe("A");
  }
});
