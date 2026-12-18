"""Let the refund worker post the decision reply to the member, and nothing more.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-18
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("GRANT USAGE ON SCHEMA public TO refund_worker")
    op.execute("GRANT SELECT ON conversations, messages TO refund_worker")
    op.execute("GRANT INSERT ON messages TO refund_worker")
    op.execute("GRANT UPDATE (status) ON conversations TO refund_worker")
    op.execute("GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO refund_worker")


def downgrade() -> None:
    op.execute("REVOKE USAGE ON ALL SEQUENCES IN SCHEMA public FROM refund_worker")
    op.execute("REVOKE ALL ON conversations, messages FROM refund_worker")
    op.execute("REVOKE USAGE ON SCHEMA public FROM refund_worker")
