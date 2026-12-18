"""Queue each staff correction as an eval candidate that Haiku drafts and a supervisor reviews.

Revision ID: 0021
Revises: 0020
Create Date: 2026-12-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision: str = "0021"
down_revision: str | None = "0020"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _timestamp(name: str) -> sa.Column[object]:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now())


def upgrade() -> None:
    op.create_table(
        "eval_candidates",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "decision_id",
            UUID(as_uuid=True),
            sa.ForeignKey("decisions.id"),
            nullable=False,
            unique=True,
        ),
        sa.Column("case_id", UUID(as_uuid=True), sa.ForeignKey("cases.id"), nullable=False),
        sa.Column(
            "refund_request_id",
            UUID(as_uuid=True),
            sa.ForeignKey("refund_requests.id"),
            nullable=False,
        ),
        sa.Column("kind", sa.String(8), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("actor_id", sa.String(32), nullable=False),
        sa.Column("reason_code", sa.String(32)),
        sa.Column("note", sa.Text),
        sa.Column("eval_note", sa.Text),
        sa.Column("draft_reply", sa.Text, nullable=False),
        sa.Column("final_reply", sa.Text, nullable=False),
        sa.Column("golden", JSONB),
        sa.Column("rationale", sa.Text),
        sa.Column("drafted_model", sa.String(80)),
        sa.Column("attempts", sa.Integer, nullable=False, server_default=sa.text("0")),
        _timestamp("next_attempt_at"),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True)),
        sa.Column("error_code", sa.String(32)),
        sa.Column("reviewed_by", sa.String(32)),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
        sa.Column("exported_at", sa.DateTime(timezone=True)),
        _timestamp("created_at"),
        _timestamp("updated_at"),
    )
    op.create_index(
        "ix_eval_candidates_status_next_attempt_at",
        "eval_candidates",
        ["status", "next_attempt_at"],
    )
    op.execute("GRANT SELECT, INSERT, UPDATE ON eval_candidates TO app_rw")


def downgrade() -> None:
    op.drop_table("eval_candidates")
