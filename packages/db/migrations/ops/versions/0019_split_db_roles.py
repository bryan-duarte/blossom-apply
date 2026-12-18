"""The database enforces who writes what: the agent logs in as agent_writer, the refund
worker as refund_worker, and app_rw can no longer switch to agent_writer.

Revision ID: 0019
Revises: 0018
Create Date: 2026-12-18
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0019"
down_revision: str | None = "0018"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("REVOKE agent_writer FROM app_rw")
    # The agent reads its checks and replaces its own open request when it proposes a new one.
    op.execute("GRANT SELECT ON refund_requests, refunded_fees TO agent_writer")
    op.execute("GRANT UPDATE (status, version, updated_at) ON refund_requests TO agent_writer")
    # The worker sends approved refunds and replies, and moves the case when they finish.
    op.execute("GRANT USAGE ON SCHEMA public TO refund_worker")
    op.execute("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO refund_worker")
    op.execute("GRANT SELECT, UPDATE ON refunds TO refund_worker")
    op.execute("GRANT SELECT, DELETE ON refunded_fees TO refund_worker")
    op.execute("GRANT SELECT, INSERT, UPDATE ON member_replies TO refund_worker")
    op.execute("GRANT SELECT, UPDATE ON cases TO refund_worker")
    op.execute("GRANT INSERT ON audit_events TO refund_worker")


def downgrade() -> None:
    op.execute("REVOKE ALL ON refunds, refunded_fees, member_replies, cases FROM refund_worker")
    op.execute("REVOKE ALL ON audit_events FROM refund_worker")
    op.execute("REVOKE USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public FROM refund_worker")
    op.execute("REVOKE USAGE ON SCHEMA public FROM refund_worker")
    op.execute("REVOKE UPDATE (status, version, updated_at) ON refund_requests FROM agent_writer")
    op.execute("REVOKE SELECT ON refund_requests, refunded_fees FROM agent_writer")
    op.execute("GRANT agent_writer TO app_rw WITH INHERIT FALSE, SET TRUE")
