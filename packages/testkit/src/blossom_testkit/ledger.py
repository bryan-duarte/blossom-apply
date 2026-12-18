"""Put one member's accounts, postings and message in the core test database."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncEngine

from blossom.core.db.core_schema import Account, Conversation, SubAccount, Transaction

CREDIT_UNION_ID = 7
POSTING_ORDER_STEP = 5
OPENING_BALANCE = Decimal("20.00")
READ_BY_BANK = "read_by_bank"


@dataclass(frozen=True)
class Posting:
    day: date
    description: str
    amount: Decimal


class Ledger:
    """Each posting gets the next posting_ref of its day and a running balance_after."""

    def __init__(self, engine: AsyncEngine, member_id: int) -> None:
        self._engine = engine
        self._member_id = member_id
        self._balances: dict[int, Decimal] = {}
        self._orders: dict[tuple[int, date], int] = {}

    async def open_checking(self, opening_balance: Decimal = OPENING_BALANCE) -> int:
        async with self._engine.begin() as connection:
            account_id = (
                await connection.execute(
                    insert(Account)
                    .values(
                        member_id=self._member_id,
                        credit_union_id=CREDIT_UNION_ID,
                        account_number=f"T{self._member_id}-{len(self._balances)}",
                        is_primary=not self._balances,
                    )
                    .returning(Account.id)
                )
            ).scalar_one()
            sub_account_id = (
                await connection.execute(
                    insert(SubAccount)
                    .values(
                        account_id=account_id,
                        type="CHECKING",
                        name="Test Checking",
                        balance=opening_balance,
                        available=opening_balance,
                    )
                    .returning(SubAccount.id)
                )
            ).scalar_one()
        self._balances[sub_account_id] = opening_balance
        return sub_account_id

    async def post(self, sub_account_id: int, posting: Posting) -> int:
        balance = self._balances[sub_account_id] + posting.amount
        order = self._orders.get((sub_account_id, posting.day), 0)
        self._balances[sub_account_id] = balance
        self._orders[(sub_account_id, posting.day)] = order + 1
        async with self._engine.begin() as connection:
            inserted = await connection.execute(
                insert(Transaction)
                .values(
                    sub_account_id=sub_account_id,
                    date=posting.day,
                    description=posting.description,
                    amount=posting.amount,
                    balance_after=balance,
                    posting_ref=f"{posting.day:%Y%m%d}-{order * POSTING_ORDER_STEP:04d}",
                )
                .returning(Transaction.id)
            )
        return inserted.scalar_one()

    async def message(self, sent_at: datetime, chosen_transaction_id: int | None = None) -> int:
        async with self._engine.begin() as connection:
            inserted = await connection.execute(
                insert(Conversation)
                .values(
                    member_id=self._member_id,
                    subject="Fee question",
                    status=READ_BY_BANK,
                    created_at=sent_at,
                    transaction_id=chosen_transaction_id,
                )
                .returning(Conversation.id)
            )
        return inserted.scalar_one()
