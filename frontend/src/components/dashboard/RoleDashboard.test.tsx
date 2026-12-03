import { render, screen } from "@testing-library/react";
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
});
