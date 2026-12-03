import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import type { components } from "../../../api/schema";
import { describeClassStatus, formatDateTime } from "../../../presentation";
import { Icon } from "../../ui/Icon/Icon";
import { StatusBadge } from "../../ui/StatusBadge/StatusBadge";
import { FutureLabel } from "../../demo/DemoSurface";
import { demoContentEnabled } from "../../../demo";
import styles from "./ClassList.module.css";

type ClassSummary = components["schemas"]["ClassSummary"];

interface ClassListProps { classes: ClassSummary[]; labelledBy: string; role: "teacher" | "student"; }

type Filter = "all" | "processing" | "retry_wait" | "ready_for_review" | "in_review" | "failed" | "published" | "expired";

const filters: { label: string; value: Filter }[] = [
  { label: "Todos los estados", value: "all" },
  { label: "En proceso", value: "processing" },
  { label: "En espera de reintento", value: "retry_wait" },
  { label: "Pendiente de revisión", value: "ready_for_review" },
  { label: "En revisión", value: "in_review" },
  { label: "Fallida", value: "failed" },
  { label: "Publicada", value: "published" },
  { label: "Caducada", value: "expired" }
];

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

function matchesFilter(summary: ClassSummary, filter: Filter) {
  if (filter === "all") return true;
  if (filter === "published") return summary.publication?.status === "published" || summary.job_state === "published";
  if (filter === "in_review") return summary.review?.status === "in_review";
  if (filter === "ready_for_review") return summary.review?.status === "pending" || summary.job_state === "ready_for_review";
  if (filter === "processing") return ["queued", "normalizing", "transcribing", "diarizing", "analyzing"].includes(summary.job_state);
  return summary.job_state === filter;
}

function FutureFilters({ role }: Pick<ClassListProps, "role">) {
  if (!demoContentEnabled) return null;

  const labels = role === "teacher"
    ? ["Idioma de aprendizaje · Todos", "Alumno o grupo · Todos", "Fecha · Todas", "Modalidad · Todas"]
    : ["Idioma de aprendizaje · Todos"];

  return <div aria-label="Filtros demostrativos futuros" className={styles.futureFilters}>
    {labels.map((label) => <span key={label}>{label}<FutureLabel><span className="sr-only">Filtro futuro demostrativo</span></FutureLabel></span>)}
  </div>;
}

/** Classes of GET /v1/classes as the API returns them; each one opens its result or, without one, its job progress. */
export function ClassList({ classes, labelledBy, role }: ClassListProps) {
  const [filter, setFilter] = useState<Filter>("all");
  const [order, setOrder] = useState<"newest" | "oldest">("newest");
  const canFilterByStatus = role === "teacher";
  const visibleClasses = useMemo(() => classes
    .filter((summary) => matchesFilter(summary, filter))
    .slice()
    .sort((left, right) => order === "newest"
      ? Date.parse(right.submitted_at) - Date.parse(left.submitted_at)
      : Date.parse(left.submitted_at) - Date.parse(right.submitted_at)), [classes, filter, order]);

  return <div className={[styles.library, role === "student" ? styles.studentLibrary : styles.teacherLibrary].join(" ")}>
    <div aria-label="Organizar clases" className={styles.toolbar}>
      <p aria-live="polite" className={styles.count}>{visibleClasses.length} {visibleClasses.length === 1 ? "clase" : "clases"}</p>
      <div className={styles.controls}>
        {canFilterByStatus && <label>Filtrar por estado<select aria-label="Filtrar por estado" onChange={(event) => setFilter(event.target.value as Filter)} value={filter}>{filters.map((item) => <option key={item.value} value={item.value}>{item.label}</option>)}</select></label>}
        <label>Ordenar por fecha<select aria-label="Ordenar por fecha" onChange={(event) => setOrder(event.target.value as "newest" | "oldest")} value={order}><option value="newest">Más recientes</option><option value="oldest">Más antiguas</option></select></label>
      </div>
    </div>
    <FutureFilters role={role} />
    {visibleClasses.length === 0 && <p className={styles.noMatches}>No hay clases que coincidan con el estado seleccionado.</p>}
    {role === "teacher" && <div aria-hidden="true" className={styles.listHeader}><span /><span>Clase</span><span>Fecha</span><span>Estado</span><span /></div>}
    <ul aria-labelledby={labelledBy} className={styles.list}>{visibleClasses.map((summary) => {
    const status = describeClassStatus(summary);
    const hasResult = summary.result_version !== null;
    const action = hasResult ? "Abrir resultado" : "Ver progreso";
    return <li className={styles.item} key={summary.class_id}>
      <div aria-hidden="true" className={styles.marker}><Icon name="document" /></div>
      <div className={styles.classColumn}>
        <h2 className={styles.title}>Clase {summary.external_class_id}</h2>
        <ClassNote role={role} summary={summary} />
      </div>
      <div className={styles.dateColumn}><span className={styles.columnLabel}>Fecha</span><p className={styles.meta}><DateTime instant={summary.submitted_at} /></p></div>
      <div className={styles.statusColumn}><span className={styles.columnLabel}>Estado</span><StatusBadge announce={false} tone={status.tone}>{status.label}</StatusBadge></div>
      <Link aria-label={`${action} de la clase ${summary.external_class_id}`} className={styles.action} to={hasResult ? `/classes/${summary.class_id}/result` : `/jobs/${summary.job_id}`}><span>{action}</span><Icon name="arrowRight" /></Link>
    </li>;
  })}</ul>
  </div>;
}
