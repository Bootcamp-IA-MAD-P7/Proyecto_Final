import type { ReactNode } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Link, Navigate, Route, Routes, useNavigate, useParams } from "react-router-dom";
import { createApiClient } from "./api/client";
import { useAuth, demoUsers } from "./auth";
import { BrandLogo } from "./components/brand/BrandLogo/BrandLogo";
import { ClassList } from "./components/classes/ClassList/ClassList";
import { RoleDashboard } from "./components/dashboard/RoleDashboard";
import { InlineNotice } from "./components/feedback/InlineNotice/InlineNotice";
import { Button } from "./components/ui/Button/Button";
import { Card } from "./components/ui/Card/Card";
import { Icon } from "./components/ui/Icon/Icon";
import { JobScreen } from "./components/processing/JobScreen";
import { UploadScreen } from "./components/processing/UploadScreen";
import { ResultExperience } from "./components/results/ResultExperience/ResultExperience";
import { AppShell } from "./layouts/AppShell/AppShell";
import { ResultView } from "./review/ResultView";

function Layout({ children }: { children: ReactNode }) {
  const { user, signOut } = useAuth();
  if (user) return <AppShell onSignOut={signOut} user={user}>{children}</AppShell>;
  return <main className="public-layout"><BrandLogo to="/" />{children}</main>;
}

/** Classes visible to the signed-in person (GET /v1/classes); the cache is keyed by identity. */
function useClassList() {
  const { token, user } = useAuth();
  return useQuery({ queryKey: ["classes", user?.id], enabled: Boolean(token && user), queryFn: async () => { const { data, error } = await createApiClient(token ?? undefined).GET("/v1/classes"); if (error || !data) throw new Error("No se pudieron cargar tus clases. Inténtalo de nuevo más tarde."); return data.classes; } });
}

function ClassListContent({ classes, empty, labelledBy, role }: { classes: ReturnType<typeof useClassList>; empty: ReactNode; labelledBy: string; role: "teacher" | "student" }) {
  if (classes.isPending) return <p role="status">Cargando clases…</p>;
  if (classes.isError) return <InlineNotice tone="error">{classes.error.message}</InlineNotice>;
  if (classes.data.length === 0) return empty;
  return <ClassList classes={classes.data} labelledBy={labelledBy} role={role} />;
}

function StudentLibrary() {
  const classes = useClassList();
  return <Layout><section aria-labelledby="student-home-title" className="classes"><div className="library-intro"><p className="eyebrow">Biblioteca de aprendizaje</p><h1 id="student-home-title">Tu espacio de aprendizaje</h1><p>Encuentra las clases publicadas en las que participas y abre cada repaso cuando lo necesites.</p></div><ClassListContent classes={classes} labelledBy="student-home-title" empty={<Card aria-labelledby="empty-state-title" className="empty-state"><Icon name="document" /><h2 id="empty-state-title">Todavía no tienes clases publicadas</h2><p>Las clases en las que participes aparecerán aquí cuando se publiquen.</p></Card>} role="student" /></section></Layout>;
}

function TeacherLibrary() {
  const { user } = useAuth(); const classes = useClassList();
  if (!user || user.role !== "teacher") return <Navigate replace to="/" />;
  return <Layout><section aria-labelledby="classes-title" className="classes"><div className="classes-header"><div className="library-intro"><p className="eyebrow">Biblioteca docente</p><h1 id="classes-title">Mis clases</h1><p>Organiza tus sesiones y revisa sus resultados antes de que finalice el plazo de publicación.</p></div><Link className="primary-link" to="/upload"><Icon name="upload" />Subir una grabación</Link></div><ClassListContent classes={classes} labelledBy="classes-title" empty={<Card aria-labelledby="teacher-empty-title" className="empty-state"><Icon name="audio" /><h2 id="teacher-empty-title">Todavía no has subido ninguna clase</h2><p>Sube una grabación para preparar su repaso.</p></Card>} role="teacher" /></section></Layout>;
}

function Login() {
  const { user, signIn } = useAuth();
  const enter = useMutation({ mutationFn: signIn });
  if (user) return <Navigate replace to="/" />;
  return <Layout><section aria-labelledby="login-title" className="login"><div className="login-intro"><p className="eyebrow">CoTeach-AI · demo</p><h1 id="login-title">Tu clase, lista para repasar.</h1><p>Transcripción, repaso pedagógico y publicación en un mismo espacio de trabajo.</p><div aria-hidden="true" className="login-scene"><span className="scene-book scene-book-one" /><span className="scene-book scene-book-two" /><span className="scene-page" /><span className="scene-plant" /></div></div><Card className="login-card" aria-label="Acceso a la demostración"><p className="eyebrow">Acceso de prueba</p><h2>Elige un perfil</h2><p className="login-help">Selecciona un perfil para acceder a tu espacio</p><div className="user-grid">{demoUsers.map((candidate) => <Button className="user-choice" disabled={enter.isPending} key={candidate.id} onClick={() => enter.mutate(candidate)} variant="secondary"><Icon name={candidate.role === "teacher" ? "audio" : "user"} /><span><strong>{candidate.name}</strong><small>{candidate.role === "teacher" ? "Docente" : "Estudiante"}</small></span><Icon name="arrowRight" /></Button>)}</div>{enter.isError && <InlineNotice tone="error">No se pudo entrar. Comprueba que la API está levantada y con el emisor de pruebas activado.</InlineNotice>}</Card></section></Layout>;
}

function Home() {
  const { user } = useAuth();
  const classes = useClassList();
  if (!user) return <Login />;
  if (classes.isPending) return <Layout><p role="status">Cargando clases…</p></Layout>;
  if (classes.isError) return <Layout><InlineNotice tone="error">{classes.error.message}</InlineNotice></Layout>;
  return <Layout><RoleDashboard classes={classes.data} name={user.name} role={user.role} /></Layout>;
}

function Classes() {
  const { user } = useAuth();
  if (!user) return <Navigate replace to="/" />;
  return user.role === "teacher" ? <TeacherLibrary /> : <StudentLibrary />;
}


function Result() {
  const { token, user } = useAuth(); const { classId = "" } = useParams(); const navigate = useNavigate();
  const resultKey = ["result", user?.id, classId] as const;
  const result = useQuery({ queryKey: resultKey, enabled: Boolean(token && user), queryFn: async () => { const { data, error } = await createApiClient(token ?? undefined).GET("/v1/classes/{class_id}/result", { params: { path: { class_id: classId } } }); if (error || !data) throw new Error("El resultado aún no está disponible."); return data; } });
  // The participants name the assigned voices and are the choices to assign them; without them the result still shows.
  const detail = useQuery({ queryKey: ["class", user?.id, classId], enabled: Boolean(token && user), retry: false, queryFn: async () => { const { data, error } = await createApiClient(token ?? undefined).GET("/v1/classes/{class_id}", { params: { path: { class_id: classId } } }); if (error || !data) throw new Error("No se pudo consultar la clase."); return data; } });
  if (!token || !user) return <Navigate replace to="/" />;
  if (result.isPending || detail.isPending) return <Layout><p>Cargando resultado…</p></Layout>;
  if (result.isError) return <Layout><InlineNotice tone="error">{result.error.message}</InlineNotice></Layout>;
  return <Layout><ResultExperience analysis={result.data.analysis} publicationStatus={result.data.publication.status} role={user.role} version={result.data.result_version}><ResultView canReview={user.role === "teacher"} onReload={() => result.refetch()} participants={detail.data?.participants ?? []} queryKey={resultKey} result={result.data} token={token} /><Button onClick={() => navigate("/classes")} variant="secondary">Volver a mis clases</Button></ResultExperience></Layout>;
}

export function App() { return <Routes><Route element={<Home />} path="/" /><Route element={<Classes />} path="/classes" /><Route element={<Layout><UploadScreen /></Layout>} path="/upload" /><Route element={<Layout><JobScreen /></Layout>} path="/jobs/:jobId" /><Route element={<Result />} path="/classes/:classId/result" /><Route element={<Navigate replace to="/" />} path="*" /></Routes>; }
