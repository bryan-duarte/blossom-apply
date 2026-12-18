"""Decisions, the refund outbox and the member reply outbox.

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _created_at() -> sa.Column[object]:
    return sa.Column(
        "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
    )


def upgrade() -> None:
    op.create_table(
        "decisions",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "refund_request_id",
            UUID(as_uuid=True),
            sa.ForeignKey("refund_requests.id"),
            nullable=False,
        ),
        sa.Column("case_id", UUID(as_uuid=True), sa.ForeignKey("cases.id"), nullable=False),
        sa.Column("actor_role", sa.String(16), nullable=False),
        sa.Column("actor_id", sa.String(32), nullable=False),
        sa.Column("action", sa.String(16), nullable=False),
        sa.Column("reason_code", sa.String(32)),
        sa.Column("note", sa.Text),
        sa.Column("draft_reply", sa.Text, nullable=False),
        sa.Column("final_reply", sa.Text, nullable=False),
        sa.Column("reply_edited", sa.Boolean, nullable=False),
        sa.Column("rules_version", sa.Integer, nullable=False),
        _created_at(),
    )
    op.create_index("ix_decisions_case_id", "decisions", ["case_id"])
    op.create_table(
        "refunds",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "case_id", UUID(as_uuid=True), sa.ForeignKey("cases.id"), nullable=False, unique=True
        ),
        sa.Column(
            "refund_request_id",
            UUID(as_uuid=True),
            sa.ForeignKey("refund_requests.id"),
            nullable=False,
        ),
        sa.Column("idem_key", UUID(as_uuid=True), nullable=False, unique=True),
        sa.Column("sub_account_id", sa.Integer, nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("final_reply", sa.Text, nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("attempts", sa.Integer, nullable=False, server_default=sa.text("0")),
        sa.Column(
            "next_attempt_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True)),
        sa.Column("provider_transaction_id", sa.Integer),
        sa.Column("last_error_code", sa.String(64)),
        _created_at(),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_index("ix_refunds_status_next_attempt", "refunds", ["status", "next_attempt_at"])
    op.create_table(
        "member_replies",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("case_id", UUID(as_uuid=True), sa.ForeignKey("cases.id"), nullable=False),
        sa.Column("conversation_id", sa.Integer, nullable=False),
        sa.Column("author_id", sa.String(32), nullable=False),
        sa.Column("body", sa.Text, nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("attempts", sa.Integer, nullable=False, server_default=sa.text("0")),
        _created_at(),
        sa.Column("sent_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_member_replies_status", "member_replies", ["status"])
    op.execute("GRANT SELECT, INSERT ON decisions TO app_rw")
    op.execute("GRANT SELECT, INSERT, UPDATE ON refunds, member_replies TO app_rw")


def downgrade() -> None:
    for table in ("member_replies", "refunds", "decisions"):
        op.drop_table(table)
