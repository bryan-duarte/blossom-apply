from datetime import date
from decimal import Decimal

from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine
from sqlalchemy.sql.dml import ReturningInsert

from blossom.core.db.core_schema import Account, Conversation, Message, SubAccount, Transaction
from blossom.evals.errors import CaseRunError
from blossom.evals.schemas import InsertedFixture
from blossom.modules.conversations.contract import ConversationStatus
from blossom.modules.eval_feedback.contract import CaseInput

# The mock maps member 900_007 to eval profile 900, so each case gets a member of its own.
EVAL_MEMBER_BLOCK = 1000
CREDIT_UNION_ID = 7
POSTING_ORDER_STEP = 5
# Past refunds post after the day entries, so a refund on the fee day keeps its own ref.
REFUND_HISTORY_FIRST_ORDER = 500


def eval_member_id(profile_id: int, case_number: int) -> int:
    if case_number >= EVAL_MEMBER_BLOCK:
        raise CaseRunError("too_many_cases_for_one_run")
    return profile_id * EVAL_MEMBER_BLOCK + case_number


def posting_ref(day: date, order: int) -> str:
    return f"{day:%Y%m%d}-{order * POSTING_ORDER_STEP:04d}"


async def insert_fixture(
    admin_engine: AsyncEngine, case_input: CaseInput, case_number: int
) -> InsertedFixture:
    member_id = eval_member_id(case_input.member_id, case_number)
    async with admin_engine.begin() as connection:
        sub_account_id = await _open_checking(connection, member_id, case_input)
        await _insert_refund_history(connection, sub_account_id, case_input)
        transaction_ids = await _insert_day_entries(connection, sub_account_id, case_input)
        conversation_id = await _inserted_id(
            connection,
            insert(Conversation)
            .values(
                member_id=member_id,
                subject=case_input.subject,
                status=ConversationStatus.WAITING_FOR_BANK,
                created_at=case_input.message_at,
            )
            .returning(Conversation.id),
        )
        await connection.execute(
            insert(Message).values(
                conversation_id=conversation_id,
                author_id=str(member_id),
                body=case_input.body,
                created_at=case_input.message_at,
            )
        )
    return InsertedFixture(
        conversation_id=conversation_id, member_id=member_id, transaction_ids=transaction_ids
    )


async def _open_checking(connection: AsyncConnection, member_id: int, case_input: CaseInput) -> int:
    account_id = await _inserted_id(
        connection,
        insert(Account)
        .values(
            member_id=member_id,
            credit_union_id=CREDIT_UNION_ID,
            account_number=f"EV{member_id}",
            is_primary=True,
        )
        .returning(Account.id),
    )
    closing_balance = case_input.balance_before + sum(
        (entry.amount for entry in case_input.day_entries), Decimal(0)
    )
    return await _inserted_id(
        connection,
        insert(SubAccount)
        .values(
            account_id=account_id,
            type="CHECKING",
            name="Everyday Checking",
            balance=closing_balance,
            available=max(closing_balance, Decimal(0)),
        )
        .returning(SubAccount.id),
    )


async def _insert_refund_history(
    connection: AsyncConnection, sub_account_id: int, case_input: CaseInput
) -> None:
    if not case_input.refund_history:
        return
    await connection.execute(
        insert(Transaction),
        [
            {
                "sub_account_id": sub_account_id,
                "date": refund.refunded_on,
                "description": refund.description,
                "amount": refund.amount,
                "balance_after": case_input.balance_before,
                "posting_ref": posting_ref(refund.refunded_on, REFUND_HISTORY_FIRST_ORDER + order),
            }
            for order, refund in enumerate(case_input.refund_history)
        ],
    )


async def _insert_day_entries(
    connection: AsyncConnection, sub_account_id: int, case_input: CaseInput
) -> dict[str, int]:
    transaction_ids: dict[str, int] = {}
    balance = case_input.balance_before
    orders_per_day: dict[date, int] = {}
    for entry in sorted(case_input.day_entries, key=lambda posting: posting.posted_on):
        balance += entry.amount
        order = orders_per_day.get(entry.posted_on, 0)
        orders_per_day[entry.posted_on] = order + 1
        transaction_ids[entry.ref] = await _inserted_id(
            connection,
            insert(Transaction)
            .values(
                sub_account_id=sub_account_id,
                date=entry.posted_on,
                description=entry.description,
                amount=entry.amount,
                balance_after=balance,
                posting_ref=posting_ref(entry.posted_on, order),
            )
            .returning(Transaction.id),
        )
    return transaction_ids


async def _inserted_id(connection: AsyncConnection, statement: ReturningInsert[int]) -> int:
    inserted = await connection.execute(statement)
    return inserted.scalar_one()
