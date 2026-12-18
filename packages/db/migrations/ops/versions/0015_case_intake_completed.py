"""Record when intake finished for a case, so a half-done intake can resume.

Revision ID: 0015
Revises: 0014
Create Date: 2026-12-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0015"
down_revision: str | None = "0014"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("cases", sa.Column("intake_completed_at", sa.DateTime(timezone=True)))
    # Cases opened before this change finished their intake as far as anyone can tell.
    op.execute("UPDATE cases SET intake_completed_at = created_at")


def downgrade() -> None:
    op.drop_column("cases", "intake_completed_at")
