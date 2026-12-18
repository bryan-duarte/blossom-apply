import random
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from core_banking_mock.errors import SimulatedOutage, SubAccountNotFound
from core_banking_mock.schemas import RefundCommand, RefundReceipt

FIND_REFUND = text("SELECT transaction_id, created_at FROM mock_refunds WHERE idem_key = :idem_key")
LOCK_SUB_ACCOUNT = text("SELECT balance FROM sub_accounts WHERE id = :sub_account_id FOR UPDATE")
INSERT_TRANSACTION = text(
    "INSERT INTO transactions (sub_account_id, date, description, amount, balance_after,"
    " posting_ref) VALUES (:sub_account_id, current_date, :description, :amount,"
    " :balance_after, next_posting_ref(:sub_account_id)) RETURNING id"
)
UPDATE_BALANCE = text(
    "UPDATE sub_accounts SET balance = :balance, available = available + :amount"
    " WHERE id = :sub_account_id"
)
INSERT_RECEIPT = text(
    "INSERT INTO mock_refunds (idem_key, transaction_id) VALUES (:idem_key, :transaction_id)"
    " RETURNING created_at"
)


async def find_refund(session: AsyncSession, idem_key: UUID) -> RefundReceipt | None:
    row = (await session.execute(FIND_REFUND, {"idem_key": idem_key})).first()
    if row is None:
        return None
    return RefundReceipt(
        idem_key=idem_key, transaction_id=row.transaction_id, posted_at=row.created_at
    )


async def execute_refund(
    sessions: async_sessionmaker[AsyncSession], command: RefundCommand, failure_rate: float
) -> RefundReceipt:
    async with sessions() as session:
        if existing := await find_refund(session, command.idem_key):
            return existing
    if random.random() < failure_rate:
        raise SimulatedOutage()
    try:
        return await _post_refund_once(sessions, command)
    except IntegrityError:
        async with sessions() as session:
            winner = await find_refund(session, command.idem_key)
        if winner is None:
            raise
        return winner


async def _post_refund_once(
    sessions: async_sessionmaker[AsyncSession], command: RefundCommand
) -> RefundReceipt:
    async with sessions.begin() as session:
        balance = await session.scalar(LOCK_SUB_ACCOUNT, {"sub_account_id": command.sub_account_id})
        if balance is None:
            raise SubAccountNotFound()
        if existing := await find_refund(session, command.idem_key):
            return existing
        new_balance = balance + command.amount
        transaction_id = await session.scalar(
            INSERT_TRANSACTION,
            {
                "sub_account_id": command.sub_account_id,
                "description": command.description,
                "amount": command.amount,
                "balance_after": new_balance,
            },
        )
        await session.execute(
            UPDATE_BALANCE,
            {
                "balance": new_balance,
                "amount": command.amount,
                "sub_account_id": command.sub_account_id,
            },
        )
        posted_at = await session.scalar(
            INSERT_RECEIPT, {"idem_key": command.idem_key, "transaction_id": transaction_id}
        )
    return RefundReceipt(
        idem_key=command.idem_key, transaction_id=transaction_id, posted_at=posted_at
    )
