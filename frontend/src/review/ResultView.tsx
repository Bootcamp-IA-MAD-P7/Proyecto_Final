import { useEffect, useRef, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import type { components } from "../api/schema";
import { createApiClient } from "../api/client";
import { InlineNotice } from "../components/feedback/InlineNotice/InlineNotice";
import { AnalysisEditor } from "../components/review/AnalysisEditor/AnalysisEditor";
import { ReviewStatus } from "../components/review/ReviewStatus/ReviewStatus";
import { TranscriptEditor } from "../components/review/TranscriptEditor/TranscriptEditor";
import { AnalysisPanel } from "../components/results/AnalysisPanel/AnalysisPanel";
import { TranscriptPanel } from "../components/results/TranscriptPanel/TranscriptPanel";
import { Button } from "../components/ui/Button/Button";
import { Icon } from "../components/ui/Icon/Icon";
import { createDraft, draftChanges, type ReviewDraft } from "./draft";

type ErrorCode = components["schemas"]["ErrorCode"];
type ErrorResponse = components["schemas"]["ErrorResponse"];
type Participant = components["schemas"]["Participant"];
type Result = components["schemas"]["Result"];

/** An error answered by the API, with its contract code. */
class ApiError extends Error {
  constructor(readonly code: ErrorCode | undefined, message: string) { super(message); }
}

function apiError(error: ErrorResponse | undefined, fallback: string) {
  return new ApiError(error?.error.code, error?.error.message ?? fallback);
}

type Notice = { tone: "success" | "warning" | "error" | "info"; text: string };

interface ResultViewProps {
  result: Result;
  participants: Participant[];
  /** The teacher may try to correct and approve: the API decides whether she can (spec frontend-experience). */
  canReview: boolean;
  token: string;
  queryKey: readonly unknown[];
  /** Reloads the current version from the API. */
  onReload: () => Promise<unknown>;
}

export function ResultView({ result, participants, canReview, token, queryKey, onReload }: ResultViewProps) {
  const queryClient = useQueryClient();
  const [draft, setDraft] = useState<ReviewDraft | null>(null);
  const [notice, setNotice] = useState<Notice | null>(null);
  const [stale, setStale] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const confirmButton = useRef<HTMLButtonElement>(null);
  const form = useRef<HTMLFormElement>(null);
  const editButton = useRef<HTMLButtonElement>(null);
  const approveButton = useRef<HTMLButtonElement>(null);
  const statusRegion = useRef<HTMLDivElement>(null);
  // Where the keyboard focus goes when the control that had it disappears.
  const [focusAfter, setFocusAfter] = useState<"edit" | "approve" | "status" | null>(null);
  useEffect(() => {
    if (!focusAfter) return;
    ({ edit: editButton, approve: approveButton, status: statusRegion })[focusAfter].current?.focus();
    setFocusAfter(null);
  }, [focusAfter]);
  const isPublished = result.publication.status === "published";
  const editable = canReview && !isPublished;

  useEffect(() => { if (confirming) confirmButton.current?.focus(); }, [confirming]);
  // Entering the edit mode moves the keyboard focus to its first field.
  const editing = draft !== null;
  useEffect(() => { if (editing) form.current?.querySelector<HTMLElement>("select:not(:disabled), textarea")?.focus(); }, [editing]);

  const conflictOrError = (error: Error) => {
    const code = error instanceof ApiError ? error.code : undefined;
    if (code === "result_version_conflict") {
      setStale(true);
      setNotice({ tone: "warning", text: "El resultado ha cambiado desde que lo abriste. No se ha sobrescrito nada: carga la versión vigente para continuar." });
    } else if (code === "result_already_published") {
      setStale(true);
      setNotice({ tone: "warning", text: "El resultado ya se ha publicado y no admite más correcciones. Carga la versión publicada." });
    } else {
      setNotice({ tone: "error", text: code === "invalid_review_changes" ? `No se ha guardado la corrección: ${error.message}` : error.message });
    }
  };

  const save = useMutation({
    // The version the draft was made from, even if the query reloaded a newer one meanwhile.
    mutationFn: async ({ expected, changes }: { expected: number; changes: components["schemas"]["ReviewChanges"] }) => {
      const { data, error } = await createApiClient(token).PATCH("/v1/classes/{class_id}/review", { params: { path: { class_id: result.class_id } }, body: { expected_result_version: expected, changes } });
      if (error || !data) throw apiError(error, "No se pudo guardar la corrección.");
      return data;
    },
    onSuccess: (saved) => {
      queryClient.setQueryData(queryKey, saved);
      setDraft(null);
      setFocusAfter("status");
      setNotice({ tone: "success", text: `Corrección guardada como versión ${saved.result_version}.` });
    },
    onError: conflictOrError
  });

  const approve = useMutation({
    mutationFn: async () => {
      const { data, error } = await createApiClient(token).POST("/v1/classes/{class_id}/approve", { params: { path: { class_id: result.class_id } }, body: { expected_result_version: result.result_version } });
      if (error || !data) throw apiError(error, "No se pudo aprobar el resultado.");
      return data;
    },
    onSuccess: ({ publication }) => {
      queryClient.setQueryData<Result>(queryKey, (current) => current && { ...current, publication, review: publication.mode === "teacher_approved" ? { ...current.review, status: "approved" } : current.review });
      setConfirming(false);
      setNotice(null);
      setFocusAfter("status");
    },
    onError: (error) => { setConfirming(false); conflictOrError(error); }
  });

  const startEditing = () => { setNotice(null); setDraft(createDraft(result)); };

  const saveDraft = () => {
    if (!draft) return;
    if (draft.analysis.items.some((item) => !item.content.trim())) {
      setNotice({ tone: "error", text: "Completa o borra los elementos del repaso que están vacíos antes de guardar." });
      return;
    }
    const changes = draftChanges(draft);
    if (!changes) { setNotice({ tone: "info", text: "No hay cambios que guardar." }); return; }
    save.mutate({ expected: draft.base.result_version, changes });
  };

  const reload = async () => {
    setDraft(null); setStale(false); setNotice(null); setConfirming(false);
    await onReload();
    setFocusAfter("status");
  };

  const busy = save.isPending || approve.isPending;

  return <>
    <div className="review-status" ref={statusRegion} tabIndex={-1}>
      <ReviewStatus result={result} showReview={canReview} />
      {notice && <InlineNotice tone={notice.tone}>{notice.text}</InlineNotice>}
    </div>
    {stale && <div className="actions"><Button onClick={() => void reload()} variant="secondary">Cargar la versión vigente</Button></div>}
    {draft
      ? <form aria-label="Corrección del resultado" className="review-form" onSubmit={(event) => { event.preventDefault(); saveDraft(); }} ref={form}>
        <div className="result-columns">
          <TranscriptEditor assignments={draft.assignments} onAssign={(speakerId, participantId) => setDraft({ ...draft, assignments: { ...draft.assignments, [speakerId]: participantId } })} onTextChange={(segmentId, text) => setDraft({ ...draft, segmentTexts: { ...draft.segmentTexts, [segmentId]: text } })} participants={participants} segmentTexts={draft.segmentTexts} transcript={draft.base.transcript} />
          <AnalysisEditor analysis={draft.analysis} onChange={(analysis) => setDraft({ ...draft, analysis })} />
        </div>
        <div className="actions">
          <Button disabled={busy || stale} type="submit"><Icon name="check" />{save.isPending ? "Guardando…" : "Guardar la corrección"}</Button>
          <Button disabled={busy} onClick={() => { setDraft(null); setNotice(null); setFocusAfter(stale ? "status" : "edit"); }} type="button" variant="secondary">Descartar los cambios</Button>
        </div>
      </form>
      : <div className="result-columns"><TranscriptPanel participants={participants} transcript={result.transcript} /><AnalysisPanel analysis={result.analysis} /></div>}
    {editable && !draft && !confirming && <div className="actions">
      <Button disabled={busy || stale} onClick={() => setConfirming(true)} ref={approveButton}><Icon name="check" />Aprobar resultado</Button>
      <Button disabled={busy || stale} onClick={startEditing} ref={editButton} variant="secondary">Corregir el resultado</Button>
    </div>}
    {editable && confirming && <section aria-labelledby="approve-confirm-title" aria-modal="true" className="confirm" role="dialog">
      <h2 id="approve-confirm-title">Confirmar publicación</h2>
      <p id="approve-confirm-text">Se publicará la versión {result.result_version} y el alumnado participante podrá verla. Después ya no se podrá corregir.</p>
      <div className="actions">
        <Button disabled={busy} onClick={() => approve.mutate()} ref={confirmButton}><Icon name="check" />{approve.isPending ? "Publicando…" : "Confirmar y publicar"}</Button>
        <Button disabled={busy} onClick={() => { setConfirming(false); setFocusAfter("approve"); }} variant="secondary">Cancelar</Button>
      </div>
    </section>}
  </>;
}
