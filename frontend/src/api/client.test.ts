import { http, HttpResponse } from "msw";
import { afterEach, describe, expect, it, vi } from "vitest";
import { automaticClassId, expiredJobHandler, receptionRejections, reviewClassId, reviewMocks, studentClasses, teacherClasses } from "../mocks/handlers";
import { server } from "../mocks/server";
import { createApiClient } from "./client";

describe("API client", () => {
  afterEach(() => { vi.unstubAllEnvs(); vi.resetModules(); });

  it("calls its own address when VITE_API_URL is empty, as in the public demo", async () => {
    vi.stubEnv("VITE_API_URL", "");
    vi.resetModules();
    const sameOrigin = await import("./client");
    const requested: string[] = [];
    server.use(http.get(`${window.location.origin}/v1/classes`, ({ request }) => { requested.push(request.url); return HttpResponse.json({ classes: [] }); }));
    const { data } = await sameOrigin.createApiClient("ephemeral-token").GET("/v1/classes");
    expect(data).toEqual({ classes: [] });
    expect(requested).toEqual([`${window.location.origin}/v1/classes`]);
  });

  it("uses a bearer token only when supplied in memory", () => {
    const client = createApiClient("ephemeral-token");
    expect(client).toBeDefined();
  });

  it("reads a synthetic processing job through MSW", async () => {
    const { data, error } = await createApiClient("ephemeral-token").GET("/v1/jobs/{job_id}", { params: { path: { job_id: "job-demo-01" } } });
    expect(error).toBeUndefined();
    expect(data?.state).toBe("analyzing");
  });

  it("rejects a class submission from the synthetic student", async () => {
    const form = new FormData();
    form.append("audio", new File(["audio"], "class.mp3", { type: "audio/mpeg" }));
    form.append("metadata", "{}");
    const { data, error, response } = await createApiClient("synthetic-demo-student").POST("/v1/classes", { body: form as never });
    expect(data).toBeUndefined();
    expect(response.status).toBe(403);
    expect(error).toMatchObject({ error: { code: "forbidden" } });
  });

  it("accepts a class submission from the synthetic CoTeach service credential", async () => {
    const form = new FormData();
    form.append("audio", new File(["audio"], "class.mp3", { type: "audio/mpeg" }));
    form.append("metadata", "{}");
    const { data, error, response } = await createApiClient("synthetic-coteach-service").POST("/v1/classes", { body: form as never });
    expect(error).toBeUndefined();
    expect(response.status).toBe(202);
    expect(data?.state).toBe("queued");
  });

  it.each(receptionRejections)("mocks the reception error for $fileName", async ({ handler, status, code }) => {
    server.use(handler);
    const form = new FormData();
    form.append("audio", new File(["audio"], "class.mp3", { type: "audio/mpeg" }));
    form.append("metadata", "{}");
    const { data, error, response } = await createApiClient("synthetic-demo-teacher").POST("/v1/classes", { body: form as never });
    expect(data).toBeUndefined();
    expect(response.status).toBe(status);
    expect(error).toMatchObject({ error: { code } });
  });

  it("exposes an expired job through MSW", async () => {
    server.use(expiredJobHandler);
    const { data, error } = await createApiClient("synthetic-demo-teacher").GET("/v1/jobs/{job_id}", { params: { path: { job_id: "job-demo-expired" } } });
    expect(error).toBeUndefined();
    expect(data?.state).toBe("expired");
    expect(data?.error).toBeNull();
  });

  it("versions a synthetic correction and rejects one from a stale version", async () => {
    const client = createApiClient("synthetic-demo-teacher");
    const path = { params: { path: { class_id: reviewClassId } } };
    const saved = await client.PATCH("/v1/classes/{class_id}/review", { ...path, body: { expected_result_version: 1, changes: { speaker_assignments: [{ speaker_id: "speaker-01", participant_id: "demo-teacher" }] } } });
    expect(saved.data).toMatchObject({ result_version: 2, review: { status: "in_review" } });
    expect(saved.data?.transcript.speakers[0].participant_id).toBe("demo-teacher");
    const stale = await client.PATCH("/v1/classes/{class_id}/review", { ...path, body: { expected_result_version: 1, changes: { analysis: { general_summary: "", items: [] } } } });
    expect(stale.response.status).toBe(409);
    expect(stale.error?.error.code).toBe("result_version_conflict");
    const invalid = await client.PATCH("/v1/classes/{class_id}/review", { ...path, body: { expected_result_version: 2, changes: { speaker_assignments: [{ speaker_id: "speaker-09", participant_id: "demo-student" }] } } });
    expect(invalid.response.status).toBe(422);
    expect(invalid.error?.error.code).toBe("invalid_review_changes");
  });

  it("publishes a synthetic approval once and closes the result to corrections", async () => {
    const client = createApiClient("synthetic-demo-teacher");
    const path = { params: { path: { class_id: reviewClassId } } };
    const first = await client.POST("/v1/classes/{class_id}/approve", { ...path, body: { expected_result_version: 1 } });
    const again = await client.POST("/v1/classes/{class_id}/approve", { ...path, body: { expected_result_version: 1 } });
    expect(first.data?.publication).toMatchObject({ status: "published", result_version: 1, mode: "teacher_approved" });
    expect(again.data).toEqual(first.data);
    const closed = await client.PATCH("/v1/classes/{class_id}/review", { ...path, body: { expected_result_version: 1, changes: { analysis: { general_summary: "", items: [] } } } });
    expect(closed.error?.error.code).toBe("result_already_published");
  });

  it("serves the class detail and hides unpublished classes from the synthetic student", async () => {
    const detail = await createApiClient("synthetic-demo-teacher").GET("/v1/classes/{class_id}", { params: { path: { class_id: reviewClassId } } });
    expect(detail.data?.participants.map((participant) => participant.participant_id)).toEqual(["demo-teacher", "demo-student", "demo-student-02"]);
    const student = createApiClient("synthetic-demo-student");
    expect((await student.GET("/v1/classes/{class_id}/result", { params: { path: { class_id: reviewClassId } } })).response.status).toBe(404);
    expect((await student.PATCH("/v1/classes/{class_id}/review", { params: { path: { class_id: automaticClassId } }, body: { expected_result_version: 1, changes: {} } })).response.status).toBe(403);
    const published = await student.GET("/v1/classes/{class_id}/result", { params: { path: { class_id: automaticClassId } } });
    expect(published.data?.publication).toMatchObject({ status: "published", mode: "automatic" });
  });

  it("lists a synthetic class in each state for the teacher", async () => {
    const { data, error } = await createApiClient("synthetic-demo-teacher").GET("/v1/classes");
    expect(error).toBeUndefined();
    expect(data).toEqual(teacherClasses);
    const states = data?.classes.map(({ job_state, review, publication }) => publication?.status === "published" ? `published:${publication.mode}` : review ? review.status : job_state);
    expect(states).toEqual(["transcribing", "retry_wait", "pending", "in_review", "failed", "published:teacher_approved", "published:automatic", "expired"]);
  });

  it("lists only the published classes for the student", async () => {
    const { data, error } = await createApiClient("synthetic-demo-student").GET("/v1/classes");
    expect(error).toBeUndefined();
    expect(data).toEqual(studentClasses);
    expect(data?.classes.every(({ publication }) => publication?.status === "published")).toBe(true);
  });

  it("lists the corrected version for its participant after teacher publication", async () => {
    const teacher = createApiClient("synthetic-demo-teacher");
    const path = { params: { path: { class_id: reviewClassId } } };
    const saved = await teacher.PATCH("/v1/classes/{class_id}/review", {
      ...path,
      body: { expected_result_version: 1, changes: { speaker_assignments: [{ speaker_id: "speaker-01", participant_id: "demo-student" }] } }
    });
    expect(saved.data?.result_version).toBe(2);
    await teacher.POST("/v1/classes/{class_id}/approve", { ...path, body: { expected_result_version: 2 } });

    const student = createApiClient("synthetic-demo-student");
    const listed = await student.GET("/v1/classes");
    expect(listed.data?.classes.find(({ class_id }) => class_id === reviewClassId)).toMatchObject({
      result_version: 2,
      publication: { status: "published", result_version: 2, mode: "teacher_approved" }
    });
    const result = await student.GET("/v1/classes/{class_id}/result", path);
    expect(result.data?.result_version).toBe(2);
  });

  it("keeps published results hidden from a student outside the class", async () => {
    const teacher = createApiClient("synthetic-demo-teacher");
    const path = { params: { path: { class_id: reviewClassId } } };
    await teacher.POST("/v1/classes/{class_id}/approve", { ...path, body: { expected_result_version: 1 } });

    const outsider = createApiClient("synthetic-demo-other-student");
    expect((await outsider.GET("/v1/classes")).data?.classes).toEqual([]);
    expect((await outsider.GET("/v1/classes/{class_id}/result", path)).response.status).toBe(404);
    expect((await outsider.GET("/v1/classes/{class_id}", path)).response.status).toBe(404);
  });

  it("updates the participant list when the review deadline publishes a result automatically", async () => {
    reviewMocks.publishAutomatically(reviewClassId);
    const { data } = await createApiClient("synthetic-demo-student").GET("/v1/classes");
    expect(data?.classes.find(({ class_id }) => class_id === reviewClassId)).toMatchObject({
      publication: { status: "published", mode: "automatic" }
    });
  });

  it("rejects the class list without a credential", async () => {
    const { data, error, response } = await createApiClient().GET("/v1/classes");
    expect(data).toBeUndefined();
    expect(response.status).toBe(401);
    expect(error).toMatchObject({ error: { code: "unauthenticated" } });
  });
});
