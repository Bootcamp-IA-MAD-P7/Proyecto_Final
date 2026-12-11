import { useMutation } from "@tanstack/react-query";
import { Navigate, useNavigate } from "react-router-dom";
import { createApiClient } from "../../api/client";
import { useAuth } from "../../auth";
import { isProcessingSimulated } from "../../demo";
import { InlineNotice } from "../feedback/InlineNotice/InlineNotice";
import { Button } from "../ui/Button/Button";
import { FilePicker } from "../ui/FilePicker/FilePicker";
import { Icon } from "../ui/Icon/Icon";
import styles from "./ProcessingScreens.module.css";

const acceptedAudio = ".ogg,.opus,.webm,.mkv,.mp3,.m4a,.mp4,.mov,.3gp,audio/ogg,audio/webm,audio/x-matroska,audio/mpeg,audio/mp4,audio/quicktime,audio/3gpp";
const metadata = { external_class_id: "demo-class-01", participant_count: 2, participants: [{ participant_id: "demo-teacher", role: "teacher" }, { participant_id: "demo-student", role: "student" }], consent_reference: "synthetic-fixture-01" };
const receptionMessages: Record<string, string> = {
  audio_too_large: "El audio supera el tamaño permitido. Reduce el tamaño del archivo y vuelve a intentarlo.",
  unsupported_audio: "El formato del audio no está admitido. Usa Opus (Ogg, WebM o Matroska), MP3 o AAC (M4A, MP4, MOV o 3GP).",
  invalid_audio_duration: "La duración del audio está fuera de los límites permitidos."
};

export function UploadScreen() {
  const { token, user } = useAuth();
  const navigate = useNavigate();
  const submit = useMutation({
    mutationFn: async (form: FormData) => {
      const { data, error, response } = await createApiClient(token ?? undefined).POST("/v1/classes", { body: form as never });
      if (response.status === 403) throw new Error("No tienes permisos para subir grabaciones. Esta acción está reservada al profesorado");
      if (error || !data) throw new Error(receptionMessages[error?.error.code ?? ""] ?? error?.error.message ?? "No se pudo enviar la clase.");
      return data;
    },
    onSuccess: ({ job_id }) => navigate(`/jobs/${job_id}`)
  });

  if (!user || user.role !== "teacher") return <Navigate replace to="/" />;

  return <section className={styles.page} aria-labelledby="upload-title">
    <header className={styles.heading}>
      <p className="eyebrow">Nueva clase</p>
      <h1 id="upload-title">Sube una grabación</h1>
      <p>Elige el audio de tu clase para preparar su transcripción y repaso pedagógico.</p>
    </header>
    <div className={[styles.surface, styles.uploadSurface].join(" ")}>
      <div className={styles.uploadMain}>
        <h2>Selecciona el audio</h2>
        <p className={styles.copy}>{isProcessingSimulated() ? "El archivo llega al servidor de la demo y se borra cuando el equipo la restablece." : "La grabación se conserva solo durante el plazo configurado y después se elimina."}</p>
        <form className={styles.uploadForm} onSubmit={(event) => { event.preventDefault(); submit.mutate(new FormData(event.currentTarget)); }}>
          {isProcessingSimulated() && <InlineNotice tone="warning">Esta demo simula el procesamiento: el resultado es siempre el mismo ejemplo y no sale de tu audio. No subas grabaciones de personas.</InlineNotice>}
          <FilePicker accept={acceptedAudio} name="audio" required />
          <input name="metadata" type="hidden" value={JSON.stringify(metadata)} />
          {submit.isError && <InlineNotice tone="error">{submit.error.message}</InlineNotice>}
          <div className={styles.actionRow}>
            <Button disabled={submit.isPending} type="submit"><Icon name="upload" />{submit.isPending ? "Enviando…" : "Enviar a procesar"}</Button>
            <Button onClick={() => navigate("/classes")} type="button" variant="secondary">Volver a mis clases</Button>
          </div>
        </form>
      </div>
      <aside className={styles.uploadSide}>
        <h3>Antes de enviar</h3>
        <p>{isProcessingSimulated() ? "Usa un audio sin voces reales, de al menos un minuto y hasta 25 MB." : "Selecciona una grabación de clase autorizada."} Al terminar, recibirás el seguimiento de su procesamiento.</p>
        {!isProcessingSimulated() && <ul><li>El archivo se eliminará al finalizar su plazo de conservación</li></ul>}
      </aside>
    </div>
  </section>;
}
