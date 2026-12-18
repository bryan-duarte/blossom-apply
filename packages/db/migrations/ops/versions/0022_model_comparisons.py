"""Store each measured run of the model mix against one strong model.

Revision ID: 0022
Revises: 0021
Create Date: 2026-12-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision: str = "0022"
down_revision: str | None = "0021"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "model_comparisons",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("dataset_version", sa.Integer, nullable=False),
        sa.Column("case_count", sa.Integer, nullable=False),
        sa.Column("judge_model", sa.String(80), nullable=False),
        sa.Column("summary", JSONB, nullable=False),
    )
    op.create_index("ix_model_comparisons_created_at", "model_comparisons", ["created_at"])
    op.execute("GRANT SELECT, INSERT ON model_comparisons TO app_rw")


def downgrade() -> None:
    op.drop_table("model_comparisons")
