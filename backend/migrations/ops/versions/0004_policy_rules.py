"""Versioned refund rule sets.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "policy_rule_sets",
        sa.Column("version", sa.Integer, primary_key=True, autoincrement=False),
        sa.Column("values", JSONB, nullable=False),
        sa.Column("created_by", sa.String(32), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.execute("GRANT SELECT, INSERT ON policy_rule_sets TO app_rw")
    op.execute("GRANT SELECT ON policy_rule_sets TO agent_writer")


def downgrade() -> None:
    op.drop_table("policy_rule_sets")
