"""One case per member conversation.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "cases",
        sa.Column(
            "id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
        ),
        sa.Column("conversation_id", sa.Integer, nullable=False, unique=True),
        sa.Column("member_id", sa.Integer, nullable=False),
        sa.Column("subject", sa.String(200), nullable=False),
        sa.Column("account_last4", sa.String(4)),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("topic", sa.String(32)),
        sa.Column("topic_probability", sa.Numeric(4, 3), nullable=False),
        sa.Column("injection_detected", sa.Boolean, nullable=False),
        sa.Column("risk_level", sa.String(16), nullable=False),
        sa.Column("risk_reasons", JSONB, nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("masked_body", sa.Text),
        sa.Column("language", sa.String(8)),
        sa.Column("pii_findings", JSONB, nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("attention_reason_code", sa.String(64)),
        sa.Column("jev_model", sa.String(80)),
        sa.Column("version", sa.Integer, nullable=False, server_default=sa.text("1")),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_index("ix_cases_topic_status", "cases", ["topic", "status"])
    op.execute("GRANT SELECT, INSERT, UPDATE ON cases TO app_rw")
    op.execute("GRANT SELECT ON cases TO agent_writer")


def downgrade() -> None:
    op.drop_table("cases")
