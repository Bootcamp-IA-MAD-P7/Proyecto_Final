import { render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, expect, it, vi } from "vitest";
import { teacherClasses } from "../../mocks/handlers";
import { RoleDashboard } from "./RoleDashboard";

afterEach(() => vi.unstubAllEnvs());

it("shows agenda, sessions and recordings only with demo content", () => {
  vi.stubEnv("VITE_DEMO_CONTENT", "true");
  render(<MemoryRouter><RoleDashboard classes={teacherClasses.classes} name="Docente" role="teacher" /></MemoryRouter>);
  expect(screen.getByText("Valencià B1")).toBeVisible();
  expect(screen.getAllByText("Català A2 · Individual")).toHaveLength(2);
  expect(screen.getAllByText("Procesada")).toHaveLength(2);
});

it("keeps both role dashboards while hiding synthetic demo details", () => {
  vi.stubEnv("VITE_DEMO_CONTENT", "false");
  const { rerender } = render(<MemoryRouter><RoleDashboard classes={teacherClasses.classes} name="Docente" role="teacher" /></MemoryRouter>);
  expect(screen.queryByText("Valencià B1")).not.toBeInTheDocument();
  expect(screen.getByText("La agenda estará disponible próximamente.")).toBeVisible();
  rerender(<MemoryRouter><RoleDashboard classes={teacherClasses.classes} name="Estudiante" role="student" /></MemoryRouter>);
  expect(screen.getByRole("heading", { name: /hola, estudiante/i })).toBeVisible();
  expect(screen.queryByText("Català A2 · Individual")).not.toBeInTheDocument();
  expect(screen.queryByText("English B1 · Conversation")).not.toBeInTheDocument();
  expect(screen.queryByText(/martes, 26 de noviembre/i)).not.toBeInTheDocument();
  expect(screen.queryByText("Past Simple vs Present Perfect")).not.toBeInTheDocument();
  expect(screen.getByText("Los filtros de idioma estarán disponibles próximamente.")).toBeVisible();
});

it("counts only unpublished reviews, including reviews already in progress", () => {
  render(<MemoryRouter><RoleDashboard classes={teacherClasses.classes} name="Docente" role="teacher" /></MemoryRouter>);

  const reviewSurface = screen.getByRole("heading", { name: "Revisión pendiente" }).closest("section")!;
  expect(within(reviewSurface).getByText("2", { exact: true })).toBeVisible();
  expect(within(reviewSurface).getByText("Clase demo-class-01")).toBeVisible();
  expect(within(reviewSurface).getByText("Clase demo-class-05")).toBeVisible();
  expect(within(reviewSurface).queryByText("Clase demo-class-automatic")).not.toBeInTheDocument();
  expect(screen.queryByText("3", { exact: true })).not.toBeInTheDocument();
});
