import type { components } from "../../api/schema";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { isDemoContentEnabled } from "../../demo";
import { describeClassStatus, formatDateTime } from "../../presentation";
import { Icon } from "../ui/Icon/Icon";
import { StatusBadge } from "../ui/StatusBadge/StatusBadge";
import styles from "./RoleDashboard.module.css";

type Summary = components["schemas"]["ClassSummary"];

interface Props {
  classes: Summary[];
  name: string;
  role: "teacher" | "student";
}

interface DemoRow {
  detail: string;
  title: string;
}

const sessions: DemoRow[] = [
  { detail: "12:00–12:45 · 1 estudiante", title: "Català A2 · Individual" },
  { detail: "10:00–11:00 · 3 estudiantes", title: "Euskera A1 · Grupo E" }
];

const recordings: DemoRow[] = [
  { detail: "24 nov · 58 min", title: "English B2 · Grupo B" },
  { detail: "23 nov · 45 min", title: "Català A2 · Individual" }
];

function FutureMarker({ label }: { label: string }) {
  return <span aria-label={`${label}: funcionalidad futura demostrativa`} className={styles.future} />;
}

function Surface({ children, label }: { children: ReactNode; label: string }) {
  return <article aria-label={`${label}: funcionalidad futura demostrativa`} className={styles.surface}>
    {children}
    <FutureMarker label={label} />
  </article>;
}

function ClassRows({ classes, empty }: { classes: Summary[]; empty: string }) {
  if (!classes.length) return <p className={styles.empty}>{empty}</p>;

  return <ul className={styles.rows}>
    {classes.slice(0, 2).map((item) => {
      const status = describeClassStatus(item);
      return <li key={item.class_id}>
        <span className={styles.icon}><Icon name="document" /></span>
        <span className={styles.rowMain}>
          <strong>Clase {item.external_class_id}</strong>
          <small>{formatDateTime(item.submitted_at)}</small>
        </span>
        <StatusBadge announce={false} compact tone={status.tone}>{status.label}</StatusBadge>
      </li>;
    })}
  </ul>;
}

function Agenda() {
  return <Surface label="Agenda docente">
    <div className={styles.agendaToolbar}>
      <div className={styles.title}><Icon name="calendar" /><h2>Mi agenda</h2></div>
      <div className={styles.segmented}><span>Semana</span><span>Mes</span></div>
    </div>
    <div className={styles.filters}><span>Todos los idiomas</span><span>Todas las modalidades</span></div>
    {isDemoContentEnabled() ? <div className={styles.week}>
      <span /><b>Lun 24</b><b>Mar 25</b><b>Mié 26</b><b>Jue 27</b><b>Vie 28</b>
      <em>10:00</em><i>English B1<small>Grupo A · 10:00–11:00</small></i><span /><i className={styles.green}>Euskera A1<small>Grupo E · 10:00–11:00</small></i><span /><i>English B2<small>Grupo B · 10:00–11:00</small></i>
      <em>12:00</em><span /><i className={styles.warm}>Català A2<small>Individual · 12:00–12:45</small></i><span /><span /><span />
      <em>16:00</em><span /><span /><span /><i className={styles.warm}>Valencià B1<small>Individual · 16:00–17:00</small></i><span />
    </div> : <p>La agenda estará disponible próximamente.</p>}
  </Surface>;
}

function SessionRows() {
  if (!isDemoContentEnabled()) return <p>Esta integración estará disponible próximamente.</p>;
  return <ul className={styles.rows}>{sessions.map((session, index) => <li key={session.title}>
    <b className={styles.date}>{25 + index}<small>NOV</small></b>
    <span className={styles.rowMain}><strong>{session.title}</strong><small>{session.detail}</small></span>
    <Icon name="chevronRight" />
  </li>)}</ul>;
}

function RecordingRows() {
  if (!isDemoContentEnabled()) return <p>Esta integración estará disponible próximamente.</p>;
  return <ul className={styles.rows}>{recordings.map((recording) => <li key={recording.title}>
    <span className={styles.icon}><Icon name="play" /></span>
    <span className={styles.rowMain}><strong>{recording.title}</strong><small>{recording.detail}</small></span>
    <span className={styles.processed}>Procesada</span>
  </li>)}</ul>;
}

function Teacher({ classes, name }: Pick<Props, "classes" | "name">) {
  const pending = classes.filter((item) =>
    item.publication?.status !== "published" &&
    (item.review?.status === "pending" || item.review?.status === "in_review" || item.job_state === "ready_for_review")
  );
  return <section className={styles.dashboard}>
    <header className={styles.pageTop}>
      <div><p className="eyebrow">Espacio docente</p><h1>¡Buenos días, {name}!</h1><p>Aquí tienes tu agenda, tus clases y las revisiones pendientes.</p></div>
      <div aria-label="Utilidades futuras" className={styles.utilities}><span aria-label="Notificaciones: funcionalidad futura demostrativa" className={styles.utility}><Icon name="bell" /></span><span aria-label="Ayuda: funcionalidad futura demostrativa" className={styles.utility}><Icon name="help" /></span></div>
    </header>
    <div className={styles.teacherGrid}>
      <Agenda />
      <div className={styles.stack}>
        <section className={styles.surface}><div className={styles.heading}><div className={styles.title}><Icon name="check" /><h2>Revisión pendiente</h2></div><b className={styles.count}>{pending.length}</b></div><ClassRows classes={pending} empty="No hay revisiones pendientes." /></section>
        <section className={styles.surface}><div className={styles.heading}><div className={styles.title}><Icon name="document" /><h2>Clases recientes</h2></div><Link className={styles.textLink} to="/classes">Ver todas</Link></div><ClassRows classes={classes} empty="Aún no hay clases recientes." /></section>
      </div>
    </div>
    <div className={styles.bottom}>
      <Surface label="Próximas sesiones"><div className={styles.title}><Icon name="calendar" /><h2>Próximas sesiones</h2></div><SessionRows /></Surface>
      <Surface label="Grabaciones recientes"><div className={styles.title}><Icon name="microphone" /><h2>Grabaciones recientes</h2></div><RecordingRows /></Surface>
    </div>
  </section>;
}

function Student({ classes, name }: Pick<Props, "classes" | "name">) {
  const demo = isDemoContentEnabled();
  return <section className={styles.dashboard}><header className={styles.pageTop}><div><p className="eyebrow">Espacio personal</p><h1>¡Hola, {name}!</h1><p>Aquí tienes tu progreso, tus próximas clases y tu material de aprendizaje.</p></div></header><div className={styles.teacherGrid}><article aria-label="Próxima clase: funcionalidad futura demostrativa" className={styles.hero}><FutureMarker label="Próxima clase" /><div><p className="eyebrow">Tu próxima clase</p><h2>{demo ? "English B1 · Conversation" : "Próxima clase"}</h2><p>{demo ? "Martes, 26 de noviembre · 17:00 – 18:00" : "Esta integración estará disponible próximamente."}</p><span className={styles.primary}>Preparar la clase</span></div><svg aria-hidden="true" viewBox="0 0 300 190"><path fill="#f7d8c7" d="M17 166C70 51 140 40 278 79v91H17Z" /><path fill="#48683f" d="M220 24c17 18 18 41 7 61-19-15-21-38-7-61Zm38 24c13 17 10 37-4 50-13-14-12-34 4-50Zm-71 13c14 15 14 34 2 49-14-13-14-32-2-49Z" /><rect fill="#b5452e" height="25" rx="4" width="132" x="111" y="118" /><rect fill="#e7b690" height="22" rx="4" width="150" x="93" y="142" /></svg></article><Surface label="Preparación de clase"><div className={styles.title}><Icon name="check" /><h2>Para preparar esta clase</h2></div>{demo ? <ul className={styles.prep}><li>Repasa la clase anterior<small>Past Simple vs Present Perfect</small></li><li>Vocabulario clave<small>Travel, experiences, holidays</small></li><li>Notas del profesor<small>Practicar preguntas con “Have you ever…?”</small></li></ul> : <p>La preparación estará disponible próximamente.</p>}</Surface></div><div className={styles.studentGrid}><Surface label="Agenda de aprendizaje"><div className={styles.title}><Icon name="calendar" /><h2>Mi agenda</h2></div><SessionRows /></Surface><section className={styles.surface}><div className={styles.title}><Icon name="book" /><h2>Mi cuaderno de aprendizaje</h2></div>{demo ? <div className={styles.pills}><span>Todas</span><span>English</span><span>Català</span><span>Euskera</span></div> : <p>Los filtros de idioma estarán disponibles próximamente.</p>}<ClassRows classes={classes} empty="Todavía no tienes clases publicadas." /></section></div></section>;
}

export function RoleDashboard(props: Props) {
  return props.role === "teacher" ? <Teacher {...props} /> : <Student {...props} />;
}
