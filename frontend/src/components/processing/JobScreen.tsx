import { useQuery } from "@tanstack/react-query";
import { Navigate, useNavigate, useParams } from "react-router-dom";
import { createApiClient } from "../../api/client";
import { useAuth } from "../../auth";
import { InlineNotice } from "../feedback/InlineNotice/InlineNotice";
import { ProgressIndicator } from "../feedback/ProgressIndicator/ProgressIndicator";
import { Button } from "../ui/Button/Button";
import { Icon } from "../ui/Icon/Icon";
import { StatusBadge } from "../ui/StatusBadge/StatusBadge";
import styles from "./ProcessingScreens.module.css";

const finishedStates = new Set(["ready_for_review", "published", "expired", "failed"]);

function ProcessingTimeline({ stage }: { stage: string | null | undefined }) {
  const stages = [
    { id: "normalizing", label: "Preparando el audio" },
    { id: "transcribing", label: "Transcribiendo" },
    { id: "diarizing", label: "Identificando voces" },
    { id: "analyzing", label: "Analizando el contenido" }
  ];
  const activeIndex = stages.findIndex(({ id }) => id === stage);
  return <div className={styles.timeline} aria-label="Etapas del procesamiento">
    <div className={[styles.step, styles.stepDone].join(" ")}><span className={styles.stepIcon}><Icon name="check" /></span><span><strong>Recepción completada</strong><small>La grabación se ha recibido.</small></span></div>
    {stages.map(({ id, label }, index) => {
      const state = activeIndex >= 0 && (index < activeIndex ? styles.stepDone : index === activeIndex ? styles.stepActive : "");
      const icon = activeIndex >= 0 && index < activeIndex ? "check" : activeIndex === index ? "audio" : "chevronRight";
      const detail = activeIndex === index ? "Etapa actual · progreso indeterminado." : activeIndex >= 0 && index < activeIndex ? "Etapa completada." : "Pendiente de las etapas anteriores.";
      return <div className={[styles.step, state].filter(Boolean).join(" ")} key={id}><span className={styles.stepIcon}><Icon name={icon} /></span><span><strong>{label}</strong><small>{detail}</small></span></div>;
    })}
  </div>;
}

export function JobScreen() {
  const { token, user } = useAuth();
  const { jobId = "" } = useParams();
  const navigate = useNavigate();
  const job = useQuery({
    queryKey: ["job", user?.id, jobId],
    enabled: Boolean(token && user),
    queryFn: async () => {
      const { data, error } = await createApiClient(token ?? undefined).GET("/v1/jobs/{job_id}", { params: { path: { job_id: jobId } } });
      if (error || !data) throw new Error("No se pudo consultar el trabajo.");
      return data;
    },
    refetchInterval: (query) => {
      const state = query.state.data?.state;
      return state && finishedStates.has(state) ? false : 800;
    }
  });

  if (!token || !user) return <Navigate replace to="/" />;
  if (job.data?.state === "ready_for_review" || job.data?.state === "published") return <Navigate replace to={`/classes/${job.data.class_id}/result`} />;

  const retrying = job.data?.state === "retry_wait";
  const failed = job.data?.state === "failed";
  const expired = job.data?.state === "expired";
  const heading = expired ? "La grabación ha caducado" : failed ? "No se pudo procesar la grabación" : retrying ? "El procesamiento se reintentará" : "Estamos preparando el repaso";

  return <section className={styles.page} aria-labelledby="job-title">
    <header className={styles.heading}>
      <p className="eyebrow">Procesamiento</p>
      <h1 id="job-title">Seguimiento de la grabación</h1>
      <p>Tu clase se prepara por etapas. Este proceso puede tardar unos minutos.</p>
    </header>
    <div className={[styles.surface, styles.processingSurface].join(" ")}>
      <div className={styles.processingMain}>
        <div className={styles.processTop}>
          <div><h2>{heading}</h2>{!failed && !expired && <StatusBadge className={styles.status} tone={retrying ? "warning" : "info"}>{retrying ? "En espera de reintento" : job.data?.state === "queued" ? "En cola" : "Procesando"}</StatusBadge>}</div>
          <Button onClick={() => navigate(0)} variant="secondary">Actualizar ahora</Button>
        </div>
        {job.isError && <InlineNotice tone="error">{job.error.message}</InlineNotice>}
        {!job.isError && !retrying && !failed && !expired && <><ProgressIndicator label="Progreso del procesamiento" /><ProcessingTimeline stage={job.data?.stage} /></>}
        {retrying && <InlineNotice tone="warning">Intento {job.data?.attempt}. {job.data?.error?.message ?? "El procesamiento se reintentará automáticamente."}</InlineNotice>}
        {failed && <InlineNotice tone="error">{job.data?.error?.message ?? "El procesamiento no pudo completarse."}</InlineNotice>}
        {expired && <InlineNotice tone="warning">El audio ya no está disponible porque ha caducado el plazo de conservación. Si el repaso ya se generó, seguirá disponible en tus clases.</InlineNotice>}
      </div>
      <aside className={styles.processingSide}>
        <h3>{expired ? "Audio y repaso" : retrying ? "En espera" : failed ? "Qué puedes hacer" : "Sobre esta clase"}</h3>
        <p>{expired ? "La caducidad elimina el audio original; no elimina un resultado pedagógico ya disponible." : retrying ? "No necesitas realizar ninguna acción. El sistema volverá a intentarlo automáticamente." : failed ? "Revisa la grabación y vuelve a enviarla desde tus clases si lo necesitas." : "Recibirás una transcripción por persona hablante y un repaso pedagógico cuando el procesamiento termine."}</p>
      </aside>
    </div>
  </section>;
}
