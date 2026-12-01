import type { components } from "../api/schema";

type Analysis = components["schemas"]["Analysis"];
type AnalysisCategory = components["schemas"]["AnalysisCategory"];
type Result = components["schemas"]["Result"];
type ReviewChanges = components["schemas"]["ReviewChanges"];

/** Local copy of the version the teacher read, edited until it is saved (design, «Web»). */
export type ReviewDraft = {
  /** The version read when the edition started: compared and sent as `expected_result_version`. */
  base: Result;
  analysis: Analysis;
  /** Text of each segment, by `segment_id`. */
  segmentTexts: Record<string, string>;
  /** Participant assigned to each voice, by `speaker_id`; null when unassigned. */
  assignments: Record<string, string | null>;
};

export function createDraft(result: Result): ReviewDraft {
  return {
    base: result,
    analysis: { general_summary: result.analysis.general_summary, items: result.analysis.items.map((item) => ({ ...item })) },
    segmentTexts: Object.fromEntries(result.transcript.segments.map((segment) => [segment.segment_id, segment.text])),
    assignments: Object.fromEntries(result.transcript.speakers.map((speaker) => [speaker.speaker_id, speaker.participant_id]))
  };
}

function sameAnalysis(left: Analysis, right: Analysis) {
  return left.general_summary === right.general_summary
    && left.items.length === right.items.length
    && left.items.every((item, index) => {
      const other = right.items[index];
      return item.item_id === other.item_id && item.category === other.category && item.content === other.content;
    });
}

/**
 * Only the sections the teacher changed, as the contract replaces each section sent and the API
 * creates a version for every accepted correction. Null when nothing changed.
 */
export function draftChanges(draft: ReviewDraft): ReviewChanges | null {
  const result = draft.base;
  const changes: ReviewChanges = {};
  if (!sameAnalysis(result.analysis, draft.analysis)) changes.analysis = draft.analysis;
  if (result.transcript.segments.some((segment) => draft.segmentTexts[segment.segment_id] !== segment.text)) {
    changes.transcript = {
      speakers: result.transcript.speakers,
      segments: result.transcript.segments.map((segment) => ({ ...segment, text: draft.segmentTexts[segment.segment_id] }))
    };
  }
  const assignments = result.transcript.speakers
    .filter((speaker) => draft.assignments[speaker.speaker_id] !== speaker.participant_id)
    .map((speaker) => ({ speaker_id: speaker.speaker_id, participant_id: draft.assignments[speaker.speaker_id] }));
  if (assignments.length > 0) changes.speaker_assignments = assignments;
  return Object.keys(changes).length > 0 ? changes : null;
}

let created = 0;

/** A new item identifier, valid for the contract and distinct from the items of the analysis. */
export function newItemId(analysis: Analysis) {
  const taken = new Set(analysis.items.map((item) => item.item_id));
  let id: string;
  do {
    created += 1;
    id = `item-teacher-${Date.now().toString(36)}-${created}`;
  } while (taken.has(id));
  return id;
}

export function addItem(analysis: Analysis, category: AnalysisCategory): Analysis {
  return { ...analysis, items: [...analysis.items, { item_id: newItemId(analysis), category, content: "" }] };
}
