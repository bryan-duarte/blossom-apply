"""Refund requests with their evidence, citations and checks.

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

MONEY = sa.Numeric(12, 2)
REQUEST_TABLES = (
    "refund_requests, refund_request_evidence, refund_request_citations, refund_request_checks"
)
CHILD_TABLES = ("refund_request_evidence", "refund_request_citations", "refund_request_checks")


def _request_reference() -> sa.Column[object]:
    return sa.Column(
        "refund_request_id",
        UUID(as_uuid=True),
        sa.ForeignKey("refund_requests.id"),
        nullable=False,
    )


def upgrade() -> None:
    op.create_table(
        "refund_requests",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("case_id", UUID(as_uuid=True), sa.ForeignKey("cases.id"), nullable=False),
        sa.Column("run_id", UUID(as_uuid=True), nullable=False, unique=True),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("recommendation", sa.String(16), nullable=False),
        sa.Column("amount", MONEY, nullable=False),
        sa.Column("sub_account_id", sa.Integer),
        sa.Column("rules_version", sa.Integer, nullable=False),
        sa.Column("verdict", sa.String(16), nullable=False),
        sa.Column("requires_supervisor", sa.Boolean, nullable=False),
        sa.Column("agent_confidence", sa.Numeric(4, 3), nullable=False),
        sa.Column("summary", sa.Text, nullable=False),
        sa.Column("draft_reply", sa.Text, nullable=False),
        sa.Column("final_reply", sa.Text),
        sa.Column("facts", JSONB, nullable=False),
        sa.Column("version", sa.Integer, nullable=False, server_default=sa.text("1")),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_index(
        "ux_refund_requests_one_open_per_case",
        "refund_requests",
        ["case_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('pending_review', 'awaiting_supervisor')"),
    )
    op.create_table(
        "refund_request_evidence",
        sa.Column("id", sa.BigInteger, sa.Identity(), primary_key=True),
        _request_reference(),
        sa.Column("ordinal", sa.Integer, nullable=False),
        sa.Column("transaction_id", sa.Integer, nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("posted_on", sa.Date, nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("amount", MONEY, nullable=False),
        sa.Column("balance_after", MONEY, nullable=False),
        sa.Column("posting_ref", sa.String(20), nullable=False),
    )
    op.create_table(
        "refund_request_citations",
        sa.Column("id", sa.BigInteger, sa.Identity(), primary_key=True),
        _request_reference(),
        sa.Column("chunk_id", sa.BigInteger, nullable=False),
        sa.Column("document_title", sa.String(200), nullable=False),
        sa.Column("heading", sa.Text, nullable=False),
        sa.Column("quote", sa.Text, nullable=False),
    )
    op.create_table(
        "refund_request_checks",
        sa.Column("id", sa.BigInteger, sa.Identity(), primary_key=True),
        _request_reference(),
        sa.Column("source", sa.String(24), nullable=False),
        sa.Column("check_id", sa.String(32), nullable=False),
        sa.Column("effect", sa.String(16), nullable=False),
        sa.Column("reason_code", sa.String(64)),
        sa.Column("requires_supervisor", sa.Boolean, nullable=False),
    )
    for table in CHILD_TABLES:
        op.create_index(f"ix_{table}_request", table, ["refund_request_id"])
    op.execute(f"REVOKE ALL ON {REQUEST_TABLES} FROM PUBLIC")
    op.execute(f"GRANT SELECT ON {REQUEST_TABLES} TO app_rw")
    op.execute(
        "GRANT UPDATE (status, final_reply, version, updated_at) ON refund_requests TO app_rw"
    )
    op.execute(f"GRANT INSERT ON {REQUEST_TABLES} TO agent_writer")


def downgrade() -> None:
    for table in (*CHILD_TABLES, "refund_requests"):
        op.drop_table(table)
