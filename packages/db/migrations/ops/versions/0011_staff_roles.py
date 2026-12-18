"""Staff members and their roles. The API reads the role from here.

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0011"
down_revision: str | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

STAFF = (
    ("S14", "Luis Ramírez", "luis"),
    ("S02", "Marta Ruiz", "supervisor"),
    ("S21", "Jordan Lee", "luis"),
    ("S07", "Sam Ortiz", "supervisor"),
)


def upgrade() -> None:
    staff = op.create_table(
        "staff",
        sa.Column("id", sa.String(16), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("role", sa.String(16), nullable=False),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.CheckConstraint("role IN ('luis', 'supervisor', 'no_access')", name="staff_role_known"),
    )
    op.bulk_insert(staff, [{"id": i, "name": n, "role": r} for i, n, r in STAFF])
    op.execute("GRANT SELECT, UPDATE (role, updated_at) ON staff TO app_rw")


def downgrade() -> None:
    op.drop_table("staff")
