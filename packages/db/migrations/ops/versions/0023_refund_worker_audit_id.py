"""Let the refund worker read back the id of the audit event that it writes.

On Postgres, SQLAlchemy adds RETURNING id to an INSERT of one row, and RETURNING needs SELECT on
that column. Without it the worker cannot record a sent refund, and the case stays refund_pending.

Revision ID: 0023
Revises: 0022
Create Date: 2026-12-18
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0023"
down_revision: str | None = "0022"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("GRANT SELECT (id) ON audit_events TO refund_worker")


def downgrade() -> None:
    op.execute("REVOKE SELECT (id) ON audit_events FROM refund_worker")
