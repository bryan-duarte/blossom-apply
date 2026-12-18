"""Core tables of the test, their indexes and the grants per role.

Revision ID: 0001
Revises:
Create Date: 2026-12-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

MONEY = sa.Numeric(12, 2)

NEXT_POSTING_REF = """
CREATE OR REPLACE FUNCTION next_posting_ref(target_sub_account_id integer)
RETURNS varchar LANGUAGE sql STABLE AS $$
  SELECT to_char(current_date, 'YYYYMMDD') || '-' || lpad(
    (COALESCE(MAX(split_part(posting_ref, '-', 2)::int), -1) + 1)::text, 4, '0')
  FROM transactions
  WHERE sub_account_id = target_sub_account_id AND date = current_date
$$
"""

CORE_TABLES = "conversations, messages, accounts, sub_accounts, transactions"


def upgrade() -> None:
    op.create_table(
        "conversations",
        sa.Column("id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("member_id", sa.Integer, nullable=False),
        sa.Column("subject", sa.String(200), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_conversations_member_id", "conversations", ["member_id"])
    op.create_table(
        "messages",
        sa.Column("id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("conversation_id", sa.Integer, sa.ForeignKey("conversations.id"), nullable=False),
        sa.Column("author_id", sa.String(32), nullable=False),
        sa.Column("body", sa.Text, nullable=False),
        sa.Column("language", sa.String(8)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_messages_conversation_id", "messages", ["conversation_id"])
    op.create_table(
        "accounts",
        sa.Column("id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("member_id", sa.Integer, nullable=False),
        sa.Column("credit_union_id", sa.Integer, nullable=False),
        sa.Column("account_number", sa.String(20), nullable=False),
        sa.Column("is_primary", sa.Boolean, nullable=False),
    )
    op.create_index("ix_accounts_member_id", "accounts", ["member_id"])
    op.create_table(
        "sub_accounts",
        sa.Column("id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("account_id", sa.Integer, sa.ForeignKey("accounts.id"), nullable=False),
        sa.Column("type", sa.String(16), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("balance", MONEY, nullable=False),
        sa.Column("available", MONEY, nullable=False),
    )
    op.create_table(
        "transactions",
        sa.Column("id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("sub_account_id", sa.Integer, sa.ForeignKey("sub_accounts.id"), nullable=False),
        sa.Column("date", sa.Date, nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("amount", MONEY, nullable=False),
        sa.Column("balance_after", MONEY, nullable=False),
        sa.Column("posting_ref", sa.String(20), nullable=False),
    )
    op.create_index(
        "ux_transactions_sub_account_posting_ref",
        "transactions",
        ["sub_account_id", "posting_ref"],
        unique=True,
    )
    op.execute(NEXT_POSTING_REF)

    op.execute(f"REVOKE ALL ON {CORE_TABLES} FROM PUBLIC")
    op.execute(f"GRANT SELECT ON {CORE_TABLES} TO app_rw, agent_ro")
    op.execute("GRANT INSERT ON conversations, messages TO app_rw")
    op.execute("GRANT UPDATE (status) ON conversations TO app_rw")
    op.execute("GRANT UPDATE (language) ON messages TO app_rw")
    op.execute("GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO app_rw")
    op.execute("GRANT SELECT ON sub_accounts, transactions TO core_mock")
    op.execute("GRANT UPDATE (balance, available) ON sub_accounts TO core_mock")
    op.execute("GRANT INSERT ON transactions TO core_mock")
    op.execute("GRANT USAGE ON SEQUENCE transactions_id_seq TO core_mock")
    op.execute("REVOKE ALL ON FUNCTION next_posting_ref(integer) FROM PUBLIC")
    op.execute("GRANT EXECUTE ON FUNCTION next_posting_ref(integer) TO core_mock")


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS next_posting_ref(integer)")
    for table in ("transactions", "sub_accounts", "accounts", "messages", "conversations"):
        op.drop_table(table)
