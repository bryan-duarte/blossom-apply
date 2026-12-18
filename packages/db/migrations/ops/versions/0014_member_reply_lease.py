"""Give the member reply outbox a lease and a backoff, as the refund outbox has.

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0014"
down_revision: str | None = "0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "member_replies",
        sa.Column(
            "next_attempt_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.add_column("member_replies", sa.Column("lease_expires_at", sa.DateTime(timezone=True)))
    op.drop_index("ix_member_replies_status", "member_replies")
    op.create_index(
        "ix_member_replies_status_next_attempt", "member_replies", ["status", "next_attempt_at"]
    )


def downgrade() -> None:
    op.drop_index("ix_member_replies_status_next_attempt", "member_replies")
    op.create_index("ix_member_replies_status", "member_replies", ["status"])
    op.drop_column("member_replies", "lease_expires_at")
    op.drop_column("member_replies", "next_attempt_at")
