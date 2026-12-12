import type { components } from "../../../api/schema";
import { formatParticipant, formatTimestamp } from "../../../presentation";
import { Card } from "../../ui/Card/Card";
import { Icon } from "../../ui/Icon/Icon";
import styles from "../editor.module.css";

type Participant = components["schemas"]["Participant"];
type Transcript = components["schemas"]["Transcript"];

interface TranscriptEditorProps {
  transcript: Transcript;
  participants: Participant[];
  segmentTexts: Record<string, string>;
  assignments: Record<string, string | null>;
  onTextChange: (segmentId: string, text: string) => void;
  onAssign: (speakerId: string, participantId: string | null) => void;
}

const roleLabels: Record<Participant["role"], string> = { teacher: "profesorado", student: "alumnado" };

/**
 * Edits the text of each intervention (segment) and the participant of each voice. Timestamps,
 * splitting or joining interventions and new voices are out of scope (proposal of the change).
 */
export function TranscriptEditor({ transcript, participants, segmentTexts, assignments, onTextChange, onAssign }: TranscriptEditorProps) {
  const voiceLabel = new Map(transcript.speakers.map((speaker, index) => [speaker.speaker_id, `Hablante ${index + 1}`]));
  const byId = new Map(participants.map((participant) => [participant.participant_id, participant]));
  const assignedLabel = (speakerId: string) => {
    const participantId = assignments[speakerId];
    const participant = participantId ? byId.get(participantId) : undefined;
    return participant ? formatParticipant(participant) : participantId ?? voiceLabel.get(speakerId) ?? speakerId;
  };

  return <Card aria-labelledby="transcript-editor-title" className={[styles.panel, "result-scroll-region"].join(" ")} tabIndex={0}>
    <h2 id="transcript-editor-title"><Icon name="document" />Corregir la transcripción</h2>
    {transcript.speakers.length === 0
      ? <p className={styles.empty}>No se ha detectado voz en esta grabación.</p>
      : <>
        <fieldset className={styles.items}>
          <legend>Voces de la clase</legend>
          {participants.length === 0 && <p className={styles.empty}>No se han podido cargar los participantes de la clase para asignar las voces.</p>}
          <div className={styles.row}>
            {transcript.speakers.map((speaker) => <div className={styles.field} key={speaker.speaker_id}>
              <label htmlFor={`voice-${speaker.speaker_id}`}>{voiceLabel.get(speaker.speaker_id)}</label>
              <select disabled={participants.length === 0} id={`voice-${speaker.speaker_id}`} onChange={(event) => onAssign(speaker.speaker_id, event.target.value || null)} value={assignments[speaker.speaker_id] ?? ""}>
                <option value="">Sin asignar</option>
                {participants.map((participant) => <option key={participant.participant_id} value={participant.participant_id}>{formatParticipant(participant)} ({roleLabels[participant.role]})</option>)}
              </select>
            </div>)}
          </div>
        </fieldset>
        <fieldset className={styles.items}>
          <legend>Intervenciones</legend>
          <ol>
            {transcript.segments.map((segment) => <li className={styles.item} key={segment.segment_id}>
              <div className={styles.field}>
                <label htmlFor={`segment-${segment.segment_id}`}>{assignedLabel(segment.speaker_id)} · <time dateTime={`PT${Math.floor(segment.start_ms / 1000)}S`}>{formatTimestamp(segment.start_ms)}</time></label>
                <textarea id={`segment-${segment.segment_id}`} onChange={(event) => onTextChange(segment.segment_id, event.target.value)} rows={2} value={segmentTexts[segment.segment_id] ?? ""} />
              </div>
            </li>)}
          </ol>
        </fieldset>
      </>}
  </Card>;
}
