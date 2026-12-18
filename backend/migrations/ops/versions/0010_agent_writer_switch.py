"""Let the app role switch to the agent writer role for request inserts only.

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-17
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("GRANT agent_writer TO app_rw WITH INHERIT FALSE, SET TRUE")


def downgrade() -> None:
    op.execute("REVOKE agent_writer FROM app_rw")
