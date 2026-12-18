"""Give each staff reply an idempotency key, so a retried send posts it once.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("messages", sa.Column("reply_id", UUID(as_uuid=True), nullable=True))
    op.create_unique_constraint("uq_messages_reply_id", "messages", ["reply_id"])


def downgrade() -> None:
    op.drop_constraint("uq_messages_reply_id", "messages")
    op.drop_column("messages", "reply_id")
