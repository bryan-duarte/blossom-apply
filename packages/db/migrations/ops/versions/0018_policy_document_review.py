"""A policy document waits for a second supervisor before the agent can search it.

Revision ID: 0018
Revises: 0017
Create Date: 2026-12-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0018"
down_revision: str | None = "0017"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("policy_documents", sa.Column("approved_by", sa.String(32)))
    op.add_column("policy_documents", sa.Column("approved_at", sa.DateTime(timezone=True)))


def downgrade() -> None:
    op.drop_column("policy_documents", "approved_at")
    op.drop_column("policy_documents", "approved_by")
