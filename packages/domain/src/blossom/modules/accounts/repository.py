from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from blossom.core.db.core_schema import Account, SubAccount, Transaction

CHECKING = "CHECKING"
TRANSACTION_LIMIT = 100


class AccountsRepository:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def checking(self, member_id: int) -> tuple[SubAccount, str] | None:
        async with self._sessions() as session:
            result = await session.execute(
                select(SubAccount, Account.account_number)
                .join(Account, Account.id == SubAccount.account_id)
                .where(Account.member_id == member_id, SubAccount.type == CHECKING)
                .order_by(Account.is_primary.desc(), SubAccount.id)
                .limit(1)
            )
            row = result.first()
            return (row[0], row[1]) if row else None

    async def transactions(self, sub_account_id: int) -> list[Transaction]:
        async with self._sessions() as session:
            rows = await session.scalars(
                select(Transaction)
                .where(Transaction.sub_account_id == sub_account_id)
                .order_by(Transaction.date.desc(), Transaction.posting_ref.desc())
                .limit(TRANSACTION_LIMIT)
            )
            return list(rows)
