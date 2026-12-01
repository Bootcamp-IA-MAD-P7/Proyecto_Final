"""Tables of classes, participants, jobs, results with their versions, and audio.

Migrations: backend/migrations.
"""

from __future__ import annotations

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Double,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB

metadata = MetaData()

ID = String(128)

classes = Table(
    "classes",
    metadata,
    Column("class_id", ID, primary_key=True),
    Column("external_class_id", ID, nullable=False),
    Column("participant_count", Integer, nullable=False),
    Column("consent_reference", String(128), nullable=False),
    Column("submitted_by", ID, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    # Idempotency-Key of the submission and the sha256 of its audio and metadata (spec
    # class-processing). NULL keys never collide, so submissions without the header are new.
    Column("idempotency_key", String(128)),
    Column("request_fingerprint", String(64)),
    UniqueConstraint("submitted_by", "idempotency_key", name="classes_idempotency_key"),
)

participants = Table(
    "participants",
    metadata,
    Column("class_id", ID, ForeignKey("classes.class_id", ondelete="CASCADE"), primary_key=True),
    Column("participant_id", ID, primary_key=True),
    Column("position", Integer, nullable=False),
    Column("role", String(16), nullable=False),
    Column("display_name", String(200)),
)

jobs = Table(
    "jobs",
    metadata,
    Column("job_id", ID, primary_key=True),
    Column(
        "class_id",
        ID,
        ForeignKey("classes.class_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    ),
    Column("state", String(32), nullable=False, index=True),
    Column("stage", String(32)),
    Column("attempt", Integer, nullable=False, server_default="0"),
    Column("error_code", String(64)),
    Column("error_message", Text),
    Column("error_retryable", Boolean),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    # Last time the job entered the queue: claim_next takes the oldest (FIFO, ADR-0002).
    Column("queued_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    # When a job in retry_wait may be claimed again (add-diarized-transcription).
    Column("next_attempt_at", DateTime(timezone=True)),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    CheckConstraint("attempt >= 0", name="jobs_attempt_non_negative"),
)

result_versions = Table(
    "result_versions",
    metadata,
    # Immutable content of each version (add-review-and-publication): version 1 is the ai's.
    Column("class_id", ID, ForeignKey("classes.class_id", ondelete="CASCADE"), primary_key=True),
    Column("result_version", Integer, primary_key=True),
    Column("transcript", JSONB, nullable=False),
    Column("analysis", JSONB, nullable=False),
    Column("origin", String(16), nullable=False),
    # Subject of the teacher's token; NULL for the ai.
    Column("created_by", ID),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    CheckConstraint("result_version > 0", name="result_versions_version_positive"),
    CheckConstraint(
        "(origin = 'ai' AND created_by IS NULL) OR (origin = 'teacher' AND created_by IS NOT NULL)",
        name="result_versions_origin",
    ),
)

results = Table(
    "results",
    metadata,
    # Header of the result of a class: the row that corrections and publications lock.
    Column("class_id", ID, ForeignKey("classes.class_id", ondelete="CASCADE"), primary_key=True),
    # Current version, whose content is in result_versions.
    Column("result_version", Integer, nullable=False),
    Column("schema_version", String(16), nullable=False),
    Column("review_status", String(16), nullable=False),
    Column("review_due_at", DateTime(timezone=True), nullable=False),
    # A published result is closed: its published version is always the current one.
    Column("published_version", Integer),
    Column("published_at", DateTime(timezone=True)),
    Column("publication_mode", String(32)),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    ForeignKeyConstraint(
        ["class_id", "result_version"],
        ["result_versions.class_id", "result_versions.result_version"],
        name="results_current_version",
    ),
    CheckConstraint(
        "(published_version IS NULL AND published_at IS NULL AND publication_mode IS NULL)"
        " OR (published_version = result_version AND published_at IS NOT NULL"
        " AND publication_mode IS NOT NULL)",
        name="results_publication",
    ),
    # Maintenance looks for the unpublished results by their deadline.
    Index(
        "results_unpublished_due",
        "review_due_at",
        postgresql_where=text("published_version IS NULL"),
    ),
)

audio_assets = Table(
    "audio_assets",
    metadata,
    Column("audio_id", ID, primary_key=True),
    Column(
        "class_id",
        ID,
        ForeignKey("classes.class_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    ),
    # Opaque name of the file in the AudioStorage: never sent to a client or a log.
    Column("storage_key", ID, nullable=False, unique=True),
    Column("format", String(16), nullable=False),
    Column("size_bytes", BigInteger, nullable=False),
    Column("duration_seconds", Double, nullable=False),
    Column("sha256", String(64), nullable=False),
    Column("received_at", DateTime(timezone=True), nullable=False),
    # Purge date (spec audio-retention): maintenance looks for the expired ones.
    Column("expires_at", DateTime(timezone=True), nullable=False, index=True),
    Column("deleted_at", DateTime(timezone=True)),
    CheckConstraint("size_bytes >= 0", name="audio_assets_size_non_negative"),
    CheckConstraint("duration_seconds >= 0", name="audio_assets_duration_non_negative"),
)
