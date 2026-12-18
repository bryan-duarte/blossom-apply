"""Record each refunded fee once, so no fee is paid back twice across cases.

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import ARRAY, UUID

revision: str = "0013"
down_revision: str | None = "0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "refund_requests",
        sa.Column(
            "fee_transaction_ids",
            ARRAY(sa.BigInteger),
            nullable=False,
            server_default=sa.text("'{}'"),
        ),
    )
    op.execute(
        """
        UPDATE refund_requests
        SET fee_transaction_ids = ARRAY(
            SELECT (fee->>'id')::bigint FROM jsonb_array_elements(facts->'fees') AS fee
        )
        """
    )
    op.create_table(
        "refunded_fees",
        sa.Column("transaction_id", sa.BigInteger, primary_key=True),
        sa.Column("refund_id", UUID(as_uuid=True), sa.ForeignKey("refunds.id"), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_index("ix_refunded_fees_refund_id", "refunded_fees", ["refund_id"])
    op.execute(
        """
        INSERT INTO refunded_fees (transaction_id, refund_id)
        SELECT DISTINCT ON (fee_id) fee_id, refunds.id
        FROM refunds
        JOIN refund_requests ON refund_requests.id = refunds.refund_request_id
        CROSS JOIN LATERAL unnest(refund_requests.fee_transaction_ids) AS fee_id
        WHERE refunds.status <> 'failed'
        ORDER BY fee_id, refunds.created_at
        """
    )
    op.execute("REVOKE ALL ON refunded_fees FROM PUBLIC")
    op.execute("GRANT SELECT, INSERT, DELETE ON refunded_fees TO app_rw")


def downgrade() -> None:
    op.drop_table("refunded_fees")
    op.drop_column("refund_requests", "fee_transaction_ids")
