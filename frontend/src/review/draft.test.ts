import { expect, it } from "vitest";
import type { components } from "../api/schema";
import { reviewMocks, reviewClassId } from "../mocks/handlers";
import { addItem, createDraft, draftChanges } from "./draft";

const result = () => reviewMocks.get(reviewClassId)! as components["schemas"]["Result"];

it("sends nothing when the teacher changed nothing", () => {
  expect(draftChanges(result(), createDraft(result()))).toBeNull();
});

it("sends only the analysis when the summary or an item changed", () => {
  const draft = createDraft(result());
  draft.analysis.items[0].category = "grammar";
  const changes = draftChanges(result(), draft);
  expect(Object.keys(changes!)).toEqual(["analysis"]);
  expect(changes!.analysis!.items[0]).toMatchObject({ item_id: "item-vocabulary", category: "grammar" });
});

it("sends the whole transcript with its voices when the text of an intervention changed", () => {
  const draft = createDraft(result());
  draft.segmentTexts["segment-02"] = "Buenos días.";
  const changes = draftChanges(result(), draft);
  expect(Object.keys(changes!)).toEqual(["transcript"]);
  expect(changes!.transcript!.speakers).toEqual(result().transcript.speakers);
  expect(changes!.transcript!.segments.map((segment) => segment.text)).toEqual(["Hoy practicamos saludos.", "Buenos días."]);
});

it("sends only the voices whose participant changed", () => {
  const draft = createDraft(result());
  draft.assignments["speaker-02"] = "demo-student";
  expect(draftChanges(result(), draft)).toEqual({ speaker_assignments: [{ speaker_id: "speaker-02", participant_id: "demo-student" }] });
});

it("adds items with identifiers that are new and valid for the contract", () => {
  const first = addItem(result().analysis, "key_concepts");
  const second = addItem(first, "key_concepts");
  const ids = second.items.map((item) => item.item_id);
  expect(new Set(ids).size).toBe(ids.length);
  expect(second.items.at(-1)).toMatchObject({ category: "key_concepts", content: "" });
  expect(second.items.at(-1)!.item_id).toMatch(/^[A-Za-z0-9][A-Za-z0-9._:-]*$/);
});
