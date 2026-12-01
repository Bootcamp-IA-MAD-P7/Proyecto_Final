import { Link } from "react-router-dom";
import type { components } from "../../../api/schema";
import { describeClassStatus, formatDateTime } from "../../../presentation";
import { StatusBadge } from "../../ui/StatusBadge/StatusBadge";
import styles from "./ClassList.module.css";

type ClassSummary = components["schemas"]["ClassSummary"];

interface ClassListProps { classes: ClassSummary[]; labelledBy: string; role: "teacher" | "student"; }

const jobNotes: Partial<Record<ClassSummary["job_state"], string>> = {
  retry_wait: "El procesamiento se reintentará automáticamente.",
  failed: "No se pudo procesar la grabación.",
  expired: "El audio ya no está disponible porque ha caducado el plazo de conservación."
};

function DateTime({ instant }: { instant: string }) {
  return <time dateTime={instant}>{formatDateTime(instant)}</time>;
}

function ClassNote({ summary, role }: { summary: ClassSummary; role: ClassListProps["role"] }) {
  const { publication, review } = summary;
  if (publication?.status === "published" && publication.published_at) {
    if (publication.mode === "automatic") return <p className={styles.note}>Publicada al vencer el plazo de revisión, el <DateTime instant={publication.published_at} />.</p>;
    return <p className={styles.note}>{role === "teacher" ? "Aprobada y publicada" : "Publicada"} el <DateTime instant={publication.published_at} />.</p>;
  }
  if (review && review.status !== "approved") return <p className={styles.note}>Se publicará el <DateTime instant={review.review_due_at} /> si no la apruebas antes.</p>;
  const note = jobNotes[summary.job_state];
  return note ? <p className={styles.note}>{note}</p> : null;
}

/** Classes of GET /v1/classes as the API returns them; each one opens its result or, without one, its job progress. */
export function ClassList({ classes, labelledBy, role }: ClassListProps) {
  return <ul aria-labelledby={labelledBy} className={styles.list}>{classes.map((summary) => {
    const status = describeClassStatus(summary);
    const hasResult = summary.result_version !== null;
    const action = hasResult ? "Abrir resultado" : "Ver progreso";
    return <li className={styles.item} key={summary.class_id}>
      <div className={styles.summary}>
        <div className={styles.header}><h2 className={styles.title}>Clase {summary.external_class_id}</h2><StatusBadge announce={false} tone={status.tone}>{status.label}</StatusBadge></div>
        <p className={styles.meta}>Enviada el <DateTime instant={summary.submitted_at} /></p>
        <ClassNote role={role} summary={summary} />
      </div>
      <Link aria-label={`${action} de la clase ${summary.external_class_id}`} className={styles.action} to={hasResult ? `/classes/${summary.class_id}/result` : `/jobs/${summary.job_id}`}>{action}</Link>
    </li>;
  })}</ul>;
}
