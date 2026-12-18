"""Give each investigation run its own agent thread; a follow-up joins the latest one.

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision: str = "0017"
down_revision: str | None = "0016"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("agent_runs", sa.Column("thread_id", UUID(as_uuid=True)))
    # Runs made before this change used the case id as their thread.
    op.execute("UPDATE agent_runs SET thread_id = case_id")
    op.alter_column("agent_runs", "thread_id", nullable=False)


def downgrade() -> None:
    op.drop_column("agent_runs", "thread_id")
