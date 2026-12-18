"""Keep the note that the agent writes for the team member when it hands a case off.

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0016"
down_revision: str | None = "0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("agent_runs", sa.Column("outcome_note", sa.Text))


def downgrade() -> None:
    op.drop_column("agent_runs", "outcome_note")
