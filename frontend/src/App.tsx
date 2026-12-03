import type { ReactNode } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Link, Navigate, Route, Routes, useNavigate, useParams } from "react-router-dom";
import { createApiClient } from "./api/client";
import { useAuth, demoUsers } from "./auth";
import { BrandLogo } from "./components/brand/BrandLogo/BrandLogo";
import { ClassList } from "./components/classes/ClassList/ClassList";
import { RoleDashboard } from "./components/dashboard/RoleDashboard";
import { InlineNotice } from "./components/feedback/InlineNotice/InlineNotice";
import { ProgressIndicator } from "./components/feedback/ProgressIndicator/ProgressIndicator";
import { Button } from "./components/ui/Button/Button";
import { Card } from "./components/ui/Card/Card";
import { FilePicker } from "./components/ui/FilePicker/FilePicker";
import { Icon } from "./components/ui/Icon/Icon";
import { StatusBadge } from "./components/ui/StatusBadge/StatusBadge";
import { AppShell } from "./layouts/AppShell/AppShell";
import { formatProcessingStage } from "./presentation";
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

function Upload() {
  const { token, user } = useAuth(); const navigate = useNavigate();
  const receptionMessages: Record<string, string> = { audio_too_large: "El audio supera el tamaño permitido. Reduce el tamaño del archivo y vuelve a intentarlo.", unsupported_audio: "El formato del audio no está admitido. Usa Opus (Ogg, WebM o Matroska), MP3 o AAC (M4A, MP4, MOV o 3GP).", invalid_audio_duration: "La duración del audio está fuera de los límites permitidos." };
  const submit = useMutation({ mutationFn: async (form: FormData) => {
    const { data, error, response } = await createApiClient(token ?? undefined).POST("/v1/classes", { body: form as never });
    if (response.status === 403) throw new Error("No tienes permisos para subir grabaciones. Esta acción está reservada al profesorado");
    if (error || !data) throw new Error(receptionMessages[error?.error.code ?? ""] ?? error?.error.message ?? "No se pudo enviar la clase.");
    return data;
  }, onSuccess: ({ job_id }) => navigate(`/jobs/${job_id}`) });
  if (!user) return <Navigate replace to="/" />;
  if (user.role !== "teacher") return <Navigate replace to="/" />;
  return <Layout><Card aria-labelledby="upload-title" className="panel upload-panel"><div><p className="eyebrow">Nueva clase</p><h1 id="upload-title">Sube una grabación</h1><p>El audio se conserva solo durante el plazo configurado y después se elimina; el resultado es la transcripción por persona hablante de tu grabación.</p></div><form onSubmit={(event) => { event.preventDefault(); submit.mutate(new FormData(event.currentTarget)); }}><FilePicker accept=".ogg,.opus,.webm,.mkv,.mp3,.m4a,.mp4,.mov,.3gp,audio/ogg,audio/webm,audio/x-matroska,audio/mpeg,audio/mp4,audio/quicktime,audio/3gpp" name="audio" required /><input name="metadata" type="hidden" value={JSON.stringify({ external_class_id: "demo-class-01", participant_count: 2, participants: [{ participant_id: "demo-teacher", role: "teacher" }, { participant_id: "demo-student", role: "student" }], consent_reference: "synthetic-fixture-01" })} /><Button type="submit" disabled={submit.isPending}><Icon name="upload" />{submit.isPending ? "Enviando…" : "Enviar a procesar"}</Button>{submit.isError && <InlineNotice tone="error">{submit.error.message}</InlineNotice>}</form></Card></Layout>;
}

const finishedStates = new Set(["ready_for_review", "published", "expired", "failed"]);

function Job() {
  const { token, user } = useAuth(); const { jobId = "" } = useParams(); const navigate = useNavigate();
  const job = useQuery({ queryKey: ["job", user?.id, jobId], enabled: Boolean(token && user), queryFn: async () => { const { data, error } = await createApiClient(token ?? undefined).GET("/v1/jobs/{job_id}", { params: { path: { job_id: jobId } } }); if (error || !data) throw new Error("No se pudo consultar el trabajo."); return data; }, refetchInterval: (query) => { const state = query.state.data?.state; return state && finishedStates.has(state) ? false : 800; } });
  if (!token || !user) return <Navigate replace to="/" />;
  // A published job is finished too (contract 0.3.0): its result opens like one pending review.
  if (job.data?.state === "ready_for_review" || job.data?.state === "published") return <Navigate replace to={`/classes/${job.data.class_id}/result`} />;
  const expired = job.data?.state === "expired";
  const retrying = job.data?.state === "retry_wait";
  const failed = job.data?.state === "failed";
  return <Layout><Card aria-labelledby="job-title" className="panel"><p className="eyebrow">Procesamiento</p><h1 id="job-title">{expired ? "Repaso no disponible" : failed ? "No se pudo procesar la grabación" : retrying ? "El procesamiento se reintentará" : "Estamos preparando el repaso"}</h1>{!expired && !failed && !retrying && <><StatusBadge tone="info">Procesando</StatusBadge><ProgressIndicator label={formatProcessingStage(job.data?.stage)} /></>}{retrying && <><StatusBadge tone="warning">En espera de reintento</StatusBadge><InlineNotice tone="warning">Intento {job.data?.attempt}. {job.data?.error?.message ?? "El procesamiento se reintentará automáticamente."}</InlineNotice></>}{failed && <InlineNotice tone="error">{job.data?.error?.message ?? "El procesamiento no pudo completarse."}</InlineNotice>}{job.isError && <InlineNotice tone="error">{job.error.message}</InlineNotice>}{expired && <InlineNotice tone="warning">El audio ya no está disponible porque ha caducado el plazo de conservación.</InlineNotice>}<Button onClick={() => navigate(0)} variant="secondary">Actualizar ahora</Button></Card></Layout>;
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
  return <Layout><section aria-labelledby="result-title" className="result"><p className="eyebrow">Resultado · v{result.data.result_version}</p><h1 id="result-title">Repaso de la clase</h1><ResultView canReview={user.role === "teacher"} onReload={() => result.refetch()} participants={detail.data?.participants ?? []} queryKey={resultKey} result={result.data} token={token} /><Button onClick={() => navigate("/classes")} variant="secondary">Volver a mis clases</Button></section></Layout>;
}

export function App() { return <Routes><Route element={<Home />} path="/" /><Route element={<Classes />} path="/classes" /><Route element={<Upload />} path="/upload" /><Route element={<Job />} path="/jobs/:jobId" /><Route element={<Result />} path="/classes/:classId/result" /><Route element={<Navigate replace to="/" />} path="*" /></Routes>; }
