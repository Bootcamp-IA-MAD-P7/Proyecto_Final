import type { ReactNode } from "react";
import type { components } from "../../../api/schema";
import { demoContentEnabled } from "../../../demo";
import { DemoSurface, FutureLabel } from "../../demo/DemoSurface";
import { Card } from "../../ui/Card/Card";
import { Icon } from "../../ui/Icon/Icon";
import styles from "./ResultExperience.module.css";

interface ResultExperienceProps {
  analysis: components["schemas"]["Analysis"];
  children: ReactNode;
  publicationStatus: "published" | "unpublished";
  role: "teacher" | "student";
  version: number;
}

const futureCopy = demoContentEnabled
  ? { session: "English B1 · Travel and holidays", detail: "Práctica de conversación", preparation: "destination · itinerary · accommodation" }
  : { session: "La agenda estará disponible próximamente.", detail: "Esta integración se mostrará cuando esté disponible.", preparation: "La preparación estará disponible próximamente." };

const november2026 = ["26", "27", "28", "29", "30", "31", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26", "27", "28", "29", "30", "1", "2", "3", "4", "5", "6"];

function CalendarAndSessions() {
  const demo = demoContentEnabled;
  return <aside className={styles.sidebar} aria-label="Información demostrativa de aprendizaje">
    <DemoSurface label="Calendario">
      <Card className={styles.futureCard}>
        <div className={styles.cardHeading}><h2><Icon name="calendar" />{demo ? "Noviembre 2026" : "Calendario"}</h2></div>
        {demo ? <div aria-label="Calendario demostrativo" className={styles.calendar}>
          {['L', 'M', 'X', 'J', 'V', 'S', 'D'].map((day) => <strong key={day}>{day}</strong>)}
          {november2026.map((day, index) => <span className={[index < 6 || index > 35 ? styles.outsideMonth : "", index === 25 ? styles.calendarMarked : ""].filter(Boolean).join(" ")} key={`${day}-${index}`}>{day}</span>)}
        </div> : <p>El calendario estará disponible próximamente.</p>}
      </Card>
    </DemoSurface>
    <DemoSurface label="Sesiones">
      <Card className={styles.futureCard}>
        <div className={styles.cardHeading}><h2><Icon name="document" />Mis sesiones</h2></div>
        {demo ? <div className={styles.session}><time>20<br /><small>NOV</small></time><p><strong>{futureCopy.session}</strong><span>{futureCopy.detail}</span></p></div> : <p>Las sesiones estarán disponibles próximamente.</p>}
      </Card>
    </DemoSurface>
  </aside>;
}

function LearningExtras() {
  return <div className={styles.extras}>
    <DemoSurface label="Audio de la clase">
      <Card className={styles.futureCard}>
        <div className={styles.cardHeading}><h2><Icon name="microphone" />Audio de la clase</h2></div>
        <p>{demoContentEnabled ? "La reproducción se integrará en una próxima versión." : "La reproducción estará disponible próximamente."}</p>
        <div aria-hidden="true" className={styles.audioTrack}><Icon name="play" /><span /></div>
      </Card>
    </DemoSurface>
    <DemoSurface label="Preparación de la próxima clase">
      <Card className={styles.futureCard}>
        <div className={styles.cardHeading}><h2><Icon name="book" />Prepara la próxima clase</h2></div>
        <p>{futureCopy.preparation}</p>
      </Card>
    </DemoSurface>
    <DemoSurface label="Participación">
      <Card className={styles.futureCard}>
        <div className={styles.cardHeading}><h2><Icon name="group" />Participación</h2></div>
        <p>La participación se mostrará cuando esta integración disponga de datos de la sesión.</p>
      </Card>
    </DemoSurface>
  </div>;
}

function Vocabulary({ analysis }: { analysis: components["schemas"]["Analysis"] }) {
  const items = analysis.items.filter((item) => item.category === "vocabulary");
  return <Card aria-labelledby="vocabulary-title" className={styles.vocabulary}>
    <h2 id="vocabulary-title"><Icon name="book" />Vocabulario de la sesión</h2>
    {items.length > 0 ? <ul>{items.map((item) => <li key={item.item_id}>{item.content}</li>)}</ul> : <p>No se han identificado elementos de vocabulario en esta clase.</p>}
  </Card>;
}

/** Persimmon composition around the contractual E5 result and review flow. */
export function ResultExperience({ analysis, children, publicationStatus, role, version }: ResultExperienceProps) {
  const teacherPublished = role === "teacher" && publicationStatus === "published";
  return <section className={styles.experience} aria-labelledby="result-title">
    <header className={styles.header}>
      <div>
        <p className="eyebrow">{role === "student" ? "Mis clases · resultado publicado" : teacherPublished ? `Resultado publicado · v${version}` : `Resultado pendiente de revisión · v${version}`}</p>
        <h1 id="result-title">Repaso de la clase</h1>
        <p>{role === "student" ? "Consulta el repaso publicado y vuelve a él cuando lo necesites." : teacherPublished ? "Este resultado está publicado y se conserva en modo de solo lectura." : "Revisa la transcripción y el repaso antes de su publicación."}</p>
      </div>
    </header>
    <div className={[styles.content, role === "teacher" ? styles.teacherContent : ""].filter(Boolean).join(" ")}>
      {role === "student" && <CalendarAndSessions />}
      <main className={styles.resultContent}>
        <nav aria-label="Secciones del resultado" className={styles.tabs}>
          <span><Icon name="document" />Resumen</span>
          <span><Icon name="document" />Transcripción</span>
          <span><Icon name="book" />Vocabulario</span>
          <span><Icon name="resource" />Notas <FutureLabel /></span>
        </nav>
        {children}
        {role === "student" && <><Vocabulary analysis={analysis} /><LearningExtras /></>}
      </main>
    </div>
  </section>;
}
