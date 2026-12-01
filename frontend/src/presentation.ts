import type { components } from "./api/schema";

type AnalysisCategory = components["schemas"]["AnalysisCategory"];
type ClassSummary = components["schemas"]["ClassSummary"];
type JobStage = components["schemas"]["JobStage"];
type Participant = components["schemas"]["Participant"];
type PublicationMode = components["schemas"]["PublicationMode"];
type ReviewStatus = components["schemas"]["ReviewStatus"];
type Transcript = components["schemas"]["Transcript"];
type TranscriptSegment = components["schemas"]["Segment"];

const stageLabels: Record<JobStage, string> = {
  normalizing: "Preparando el audio",
  transcribing: "Transcribiendo",
  diarizing: "Identificando voces",
  analyzing: "Analizando el contenido"
};

/** Pedagogical categories in the order the review presents them. */
export const analysisCategories: AnalysisCategory[] = [
  "vocabulary",
  "grammar",
  "errors_corrections",
  "reinforced_successes",
  "key_concepts",
  "resolved_questions"
];

const categoryLabels: Record<AnalysisCategory, string> = {
  vocabulary: "Vocabulario",
  grammar: "Gramática y construcciones",
  errors_corrections: "Errores y correcciones",
  reinforced_successes: "Aciertos reforzados",
  key_concepts: "Explicaciones o conceptos clave",
  resolved_questions: "Dudas resueltas"
};

const reviewStatusLabels: Record<ReviewStatus, string> = {
  pending: "Pendiente de revisión",
  in_review: "En revisión",
  approved: "Aprobado"
};

const publicationModeLabels: Record<PublicationMode, string> = {
  teacher_approved: "Resultado aprobado y publicado",
  automatic: "Publicado automáticamente al vencer el plazo de revisión"
};

export function formatReviewStatus(status: ReviewStatus) {
  return reviewStatusLabels[status];
}

export function formatPublicationMode(mode: PublicationMode) {
  return publicationModeLabels[mode];
}

/** Date and time of an API instant (UTC) in the local time zone of the browser, unless one is given. */
export function formatDateTime(instant: string, timeZone?: string) {
  return new Intl.DateTimeFormat("es-ES", { dateStyle: "long", timeStyle: "short", timeZone }).format(new Date(instant));
}

/** Name of a participant of the class, or its identifier when the API has no name for it. */
export function formatParticipant(participant: Participant) {
  return participant.display_name ?? participant.participant_id;
}

export type ClassStatus = { label: string; tone: "success" | "warning" | "danger" | "info" };

const classStates: Partial<Record<ClassSummary["job_state"], ClassStatus>> = {
  retry_wait: { label: "En espera de reintento", tone: "warning" },
  failed: { label: "Fallida", tone: "danger" },
  expired: { label: "Caducada", tone: "danger" }
};

/** State of a class of the list, from its job, its review and its publication as the API returns them. */
export function describeClassStatus(summary: Pick<ClassSummary, "job_state" | "result_version" | "review" | "publication">): ClassStatus {
  if (summary.publication?.status === "published" || summary.job_state === "published") return { label: "Publicada", tone: "success" };
  if (summary.review?.status === "in_review") return { label: formatReviewStatus("in_review"), tone: "info" };
  if (summary.review) return { label: formatReviewStatus("pending"), tone: "warning" };
  return classStates[summary.job_state] ?? { label: "En proceso", tone: "info" };
}

export function formatProcessingStage(stage: JobStage | null | undefined) {
  return stage ? stageLabels[stage] : "En cola";
}

export function formatAnalysisCategory(category: AnalysisCategory) {
  return categoryLabels[category];
}

export function formatTimestamp(milliseconds: number) {
  const totalSeconds = Math.floor(milliseconds / 1000);
  const seconds = totalSeconds % 60;
  const totalMinutes = Math.floor(totalSeconds / 60);
  const minutes = totalMinutes % 60;
  const prefix = totalMinutes >= 60 ? `${Math.floor(totalMinutes / 60)}:${String(minutes).padStart(2, "0")}` : String(minutes).padStart(2, "0");
  return `${prefix}:${String(seconds).padStart(2, "0")}`;
}

/**
 * Label of each voice: the participant assigned by the teacher (name, or identifier when the
 * name is unknown) or "Hablante N" in the order the voices are declared.
 */
export function speakerLabels(transcript: Transcript, participants: Participant[] = []) {
  const byId = new Map(participants.map((participant) => [participant.participant_id, participant]));
  return new Map(transcript.speakers.map((speaker, index) => {
    const participant = speaker.participant_id ? byId.get(speaker.participant_id) : undefined;
    const label = participant ? formatParticipant(participant) : speaker.participant_id ?? `Hablante ${index + 1}`;
    return [speaker.speaker_id, label];
  }));
}

export type SpeakerIntervention = { speakerId: string; speakerPosition: number; startMs: number; text: string };

export function groupSpeakerInterventions(transcript: Transcript): SpeakerIntervention[] {
  const speakerPositions = new Map(transcript.speakers.map((speaker, index) => [speaker.speaker_id, index + 1]));
  return transcript.segments.reduce<SpeakerIntervention[]>((interventions, segment: TranscriptSegment) => {
    const speakerPosition = speakerPositions.get(segment.speaker_id);
    const previous = interventions.at(-1);
    if (previous && previous.speakerPosition === speakerPosition) {
      previous.text = `${previous.text} ${segment.text}`;
      return interventions;
    }
    return [...interventions, { speakerId: segment.speaker_id, speakerPosition: speakerPosition ?? 0, startMs: segment.start_ms, text: segment.text }];
  }, []);
}
