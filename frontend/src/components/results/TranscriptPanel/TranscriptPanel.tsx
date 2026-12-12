import type { components } from "../../../api/schema";
import { groupSpeakerInterventions, formatTimestamp, speakerLabels } from "../../../presentation";
import { Card } from "../../ui/Card/Card";
import { Icon } from "../../ui/Icon/Icon";
import styles from "./TranscriptPanel.module.css";

interface TranscriptPanelProps {
  transcript: components["schemas"]["Transcript"];
  /** Participants of the class, to name the voices assigned by the teacher. */
  participants?: components["schemas"]["Participant"][];
}

export function TranscriptPanel({ transcript, participants }: TranscriptPanelProps) {
  const interventions = groupSpeakerInterventions(transcript);
  const labels = speakerLabels(transcript, participants);
  return <Card aria-labelledby="transcript-title" className="result-scroll-region" tabIndex={0}><h2 id="transcript-title"><Icon name="document" />Transcripción</h2>{interventions.length === 0 ? <p className={styles.empty}>No se ha detectado voz en esta grabación.</p> : <div className={styles.interventions}>{interventions.map((intervention, index) => <article className={styles.intervention} key={`${intervention.speakerPosition}-${index}`}><p className={styles.speaker}>{labels.get(intervention.speakerId) ?? `Hablante ${intervention.speakerPosition}`}</p><div><time dateTime={`PT${Math.floor(intervention.startMs / 1000)}S`}>{formatTimestamp(intervention.startMs)}</time><p>{intervention.text}</p></div></article>)}</div>}</Card>;
}
