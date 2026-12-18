"""Refund receipts of the core-banking mock, keyed by the idempotency key.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "mock_refunds",
        sa.Column("idem_key", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "transaction_id", sa.Integer, sa.ForeignKey("transactions.id"), nullable=False
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.execute("REVOKE ALL ON mock_refunds FROM PUBLIC")
    op.execute("GRANT SELECT, INSERT ON mock_refunds TO core_mock")


def downgrade() -> None:
    op.drop_table("mock_refunds")
