import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, expect, it, vi } from "vitest";
import { InlineNotice } from "./feedback/InlineNotice/InlineNotice";
import { ProgressIndicator } from "./feedback/ProgressIndicator/ProgressIndicator";
import { Button } from "./ui/Button/Button";
import { Card } from "./ui/Card/Card";
import { FilePicker } from "./ui/FilePicker/FilePicker";
import { StatusBadge } from "./ui/StatusBadge/StatusBadge";
import { AppShell } from "../layouts/AppShell/AppShell";
import { TranscriptPanel } from "./results/TranscriptPanel/TranscriptPanel";
import { AnalysisPanel } from "./results/AnalysisPanel/AnalysisPanel";
import { ResultExperience } from "./results/ResultExperience/ResultExperience";

afterEach(() => vi.unstubAllEnvs());

it("renders button variants as accessible buttons", () => {
  render(<><Button>Continuar</Button><Button disabled variant="secondary">Cancelar</Button><Button variant="text">Volver</Button></>);
  expect(screen.getByRole("button", { name: "Continuar" })).toBeEnabled();
  expect(screen.getByRole("button", { name: "Cancelar" })).toBeDisabled();
  expect(screen.getByRole("button", { name: "Volver" })).toBeVisible();
});

it("renders a labelled card as a region", () => {
  render(<Card aria-label="Detalle de la clase">Contenido de la clase</Card>);
  expect(screen.getByRole("region", { name: "Detalle de la clase" })).toHaveTextContent("Contenido de la clase");
});

it("exposes badge text in a status region", () => {
  render(<StatusBadge tone="success">Procesada</StatusBadge>);
  const badge = screen.getByRole("status");
  expect(badge).toHaveTextContent("Procesada");
  expect(badge.querySelector("svg")).toBeTruthy();
  expect(badge).not.toHaveTextContent("✓");
});

it("keeps the default and compact badge variants distinct", () => {
  const { rerender } = render(<StatusBadge tone="success">Procesada</StatusBadge>);
  expect(screen.getByRole("status").className).not.toContain("compact");
  rerender(<StatusBadge compact tone="success">Procesada</StatusBadge>);
  expect(screen.getByRole("status").className).toContain("compact");
});

it("uses an alert for an error notice and a polite status for information", () => {
  const { rerender } = render(<InlineNotice tone="error">No se pudo enviar la clase.</InlineNotice>);
  const alert = screen.getByRole("alert");
  expect(alert).toHaveTextContent("Error: No se pudo enviar la clase.");
  expect(alert.querySelector("svg")).toBeTruthy();
  rerender(<InlineNotice>La clase se está procesando.</InlineNotice>);
  expect(screen.getByRole("status")).toHaveTextContent("Información: La clase se está procesando.");
});

it("announces progress with a bounded accessible value", () => {
  render(<ProgressIndicator label="Procesando grabación" value={120} />);
  expect(screen.getByRole("progressbar", { name: "Procesando grabación" })).toHaveValue(100);
  expect(screen.getByText("100%")).toBeVisible();
});

it("uses indeterminate progress when the API does not provide a percentage", () => {
  render(<ProgressIndicator label="Transcribiendo" />);
  expect(screen.getByRole("progressbar", { name: "Transcribiendo" })).not.toHaveAttribute("value");
  expect(screen.queryByText(/^\d+%$/)).not.toBeInTheDocument();
});

it("keeps the future result surfaces informative and non-operational", () => {
  render(<ResultExperience analysis={{ general_summary: "", items: [] }} publicationStatus="published" role="student" version={1}><p>Contenido contractual</p></ResultExperience>);
  expect(screen.getByLabelText(/calendario: funcionalidad futura demostrativa/i)).toBeVisible();
  expect(screen.getByLabelText(/audio de la clase: funcionalidad futura demostrativa/i)).toBeVisible();
  expect(screen.queryByRole("button", { name: /audio|calendario|prepara/i })).not.toBeInTheDocument();
});

it("removes synthetic calendar and session data when demo content is disabled", async () => {
  vi.stubEnv("VITE_DEMO_CONTENT", "false");
  vi.resetModules();
  const { ResultExperience: NonDemoResultExperience } = await import("./results/ResultExperience/ResultExperience");
  render(<NonDemoResultExperience analysis={{ general_summary: "", items: [] }} publicationStatus="published" role="student" version={1}><p>Contenido contractual</p></NonDemoResultExperience>);
  expect(screen.queryByText("Noviembre 2026")).not.toBeInTheDocument();
  expect(screen.queryByText("English B1 · Travel and holidays")).not.toBeInTheDocument();
  expect(screen.getByText("El calendario estará disponible próximamente.")).toBeVisible();
  expect(screen.getByText("Las sesiones estarán disponibles próximamente.")).toBeVisible();
});

it("keeps the file picker accessible through its associated label", () => {
  render(<FilePicker accept=".mp3" name="audio" required />);
  const input = screen.getByLabelText("Audio") as HTMLInputElement;
  expect(input).toBeRequired();
  expect(input.accept).toBe(".mp3");
});

it("groups consecutive segments by speaker and formats timestamps", () => {
  render(<TranscriptPanel transcript={{ speakers: [{ speaker_id: "speaker-01", participant_id: null }, { speaker_id: "speaker-02", participant_id: null }], segments: [{ segment_id: "segment-01", start_ms: 62000, end_ms: 64000, speaker_id: "speaker-01", text: "Buenos" }, { segment_id: "segment-02", start_ms: 64000, end_ms: 66000, speaker_id: "speaker-01", text: "días." }, { segment_id: "segment-03", start_ms: 3723000, end_ms: 3725000, speaker_id: "speaker-02", text: "Hola." }] }} />);
  expect(screen.getByText("Hablante 1")).toBeVisible();
  expect(screen.getByText("Buenos días.")).toBeVisible();
  expect(screen.getByText("01:02")).toBeVisible();
  expect(screen.getByText("Hablante 2")).toBeVisible();
  expect(screen.getByText("1:02:03")).toBeVisible();
});

it("explains when a transcript has no detected voice", () => {
  render(<TranscriptPanel transcript={{ speakers: [], segments: [] }} />);
  expect(screen.getByText(/no se ha detectado voz/i)).toBeVisible();
});

it("presents the summary before all six pedagogical categories", () => {
  render(<AnalysisPanel analysis={{ general_summary: "Resumen sintético de la sesión.", items: [
    { item_id: "item-01", category: "vocabulary", content: "saludo" },
    { item_id: "item-02", category: "grammar", content: "pregunta corta" }
  ] }} />);
  const summary = screen.getByRole("heading", { name: "Resumen de la clase" });
  const vocabulary = screen.getByRole("heading", { name: "Vocabulario" });
  expect(summary.compareDocumentPosition(vocabulary) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  for (const category of ["Vocabulario", "Gramática y construcciones", "Errores y correcciones", "Aciertos reforzados", "Explicaciones o conceptos clave", "Dudas resueltas"]) {
    expect(screen.getByRole("heading", { name: category })).toBeVisible();
  }
  expect(screen.getByText("saludo")).toBeVisible();
  expect(screen.getAllByText("Sin elementos identificados en esta categoría.")).toHaveLength(4);
});

it("makes an empty analysis explicit without inventing pedagogical items", () => {
  render(<AnalysisPanel analysis={{ general_summary: "", items: [] }} />);
  expect(screen.getByText(/todavía no contiene elementos/i)).toBeVisible();
  expect(screen.getByText(/no hay resumen general disponible/i)).toBeVisible();
  expect(screen.getAllByText("Sin elementos identificados en esta categoría.")).toHaveLength(6);
});

it("uses router navigation for the signed-in brand in the app shell", () => {
  render(<MemoryRouter><AppShell onSignOut={() => undefined} user={{ name: "Docente de prueba", role: "teacher" }}>Contenido</AppShell></MemoryRouter>);
  const brand = screen.getByRole("link", { name: "CoTeach-AI" });
  expect(brand).toHaveAttribute("href", "/");
  brand.focus();
  expect(document.activeElement).toBe(brand);
  expect(fireEvent.click(brand)).toBe(false);
});
