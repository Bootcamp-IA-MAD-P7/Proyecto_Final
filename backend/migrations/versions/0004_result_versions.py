"""Versions of a result and its header (add-review-and-publication).

Revision ID: 0004
Revises: 0003

Each existing `results.body` becomes version 1 of the ai and the header keeps its review,
deadline and publication unchanged. The downgrade rebuilds `body` from the current version.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

HEADER_COLUMNS = (
    ("schema_version", sa.String(16)),
    ("review_status", sa.String(16)),
    ("review_due_at", sa.DateTime(timezone=True)),
    ("published_version", sa.Integer()),
    ("published_at", sa.DateTime(timezone=True)),
    ("publication_mode", sa.String(32)),
)
REQUIRED = ("schema_version", "review_status", "review_due_at")


def upgrade() -> None:
    op.create_table(
        "result_versions",
        sa.Column(
            "class_id",
            sa.String(128),
            sa.ForeignKey("classes.class_id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("result_version", sa.Integer(), primary_key=True),
        sa.Column("transcript", JSONB(), nullable=False),
        sa.Column("analysis", JSONB(), nullable=False),
        sa.Column("origin", sa.String(16), nullable=False),
        sa.Column("created_by", sa.String(128)),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.CheckConstraint("result_version > 0", name="result_versions_version_positive"),
        sa.CheckConstraint(
            "(origin = 'ai' AND created_by IS NULL)"
            " OR (origin = 'teacher' AND created_by IS NOT NULL)",
            name="result_versions_origin",
        ),
    )
    for name, type_ in HEADER_COLUMNS:
        op.add_column("results", sa.Column(name, type_))

    op.execute(
        """
        INSERT INTO result_versions (class_id, result_version, transcript, analysis, origin,
                                     created_by, created_at)
        SELECT class_id, result_version, body -> 'transcript', body -> 'analysis', 'ai', NULL,
               created_at
        FROM results
        """
    )
    op.execute(
        """
        UPDATE results SET
            schema_version = body ->> 'schema_version',
            review_status = body -> 'review' ->> 'status',
            review_due_at = (body -> 'review' ->> 'review_due_at')::timestamptz,
            published_version = (body -> 'publication' ->> 'result_version')::integer,
            published_at = (body -> 'publication' ->> 'published_at')::timestamptz,
            publication_mode = body -> 'publication' ->> 'mode'
        """
    )

    for name in REQUIRED:
        op.alter_column("results", name, nullable=False)
    op.drop_column("results", "body")
    op.create_foreign_key(
        "results_current_version",
        "results",
        "result_versions",
        ["class_id", "result_version"],
        ["class_id", "result_version"],
    )
    op.create_check_constraint(
        "results_publication",
        "results",
        "(published_version IS NULL AND published_at IS NULL AND publication_mode IS NULL)"
        " OR (published_version = result_version AND published_at IS NOT NULL"
        " AND publication_mode IS NOT NULL)",
    )
    op.create_index(
        "results_unpublished_due",
        "results",
        ["review_due_at"],
        postgresql_where=sa.text("published_version IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("results_unpublished_due", table_name="results")
    op.drop_constraint("results_publication", "results", type_="check")
    op.drop_constraint("results_current_version", "results", type_="foreignkey")
    op.add_column("results", sa.Column("body", JSONB()))
    op.execute(
        """
        UPDATE results AS r SET body = jsonb_build_object(
            'schema_version', r.schema_version,
            'class_id', r.class_id,
            'result_version', r.result_version,
            'transcript', v.transcript,
            'analysis', v.analysis,
            'review', jsonb_build_object(
                'status', r.review_status,
                'review_due_at', to_jsonb(r.review_due_at)
            ),
            'publication', jsonb_build_object(
                'status', CASE WHEN r.published_version IS NULL
                               THEN 'unpublished' ELSE 'published' END,
                'result_version', r.published_version,
                'published_at', to_jsonb(r.published_at),
                'mode', r.publication_mode
            )
        )
        FROM result_versions AS v
        WHERE v.class_id = r.class_id AND v.result_version = r.result_version
        """
    )
    op.alter_column("results", "body", nullable=False)
    for name, _ in reversed(HEADER_COLUMNS):
        op.drop_column("results", name)
    op.drop_table("result_versions")
