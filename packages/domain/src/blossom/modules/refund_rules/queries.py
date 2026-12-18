from datetime import date
from decimal import Decimal

from sqlalchemy import ColumnElement, and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from blossom.core.db.core_schema import Account, Conversation, SubAccount, Transaction
from blossom.modules.refund_rules.contract import TransactionKind, TransactionView

REFUND_MARKER = "fee refund"


def _matches_any(patterns: list[str]) -> ColumnElement[bool]:
    return or_(
        *(Transaction.description.icontains(pattern, autoescape=True) for pattern in patterns)
    )


def fee_filter(patterns: list[str]) -> ColumnElement[bool]:
    is_refund = Transaction.description.icontains(REFUND_MARKER, autoescape=True)
    return and_(Transaction.amount < 0, _matches_any(patterns), ~is_refund)


def refund_filter(patterns: list[str]) -> ColumnElement[bool]:
    is_refund = Transaction.description.icontains(REFUND_MARKER, autoescape=True)
    return and_(Transaction.amount > 0, is_refund, _matches_any(patterns))


def _member_sub_accounts(member_id: int) -> ColumnElement[bool]:
    member_sub_account_ids = (
        select(SubAccount.id)
        .join(Account, Account.id == SubAccount.account_id)
        .where(Account.member_id == member_id)
    )
    return Transaction.sub_account_id.in_(member_sub_account_ids)


def _kind(transaction: Transaction, fee_patterns: list[str]) -> TransactionKind:
    description = transaction.description.lower()
    if transaction.amount > 0:
        return "refund" if REFUND_MARKER in description else "deposit"
    is_fee = any(pattern.lower() in description for pattern in fee_patterns)
    return "fee" if is_fee else "payment"


def _view(transaction: Transaction, fee_patterns: list[str]) -> TransactionView:
    return TransactionView(
        id=transaction.id,
        sub_account_id=transaction.sub_account_id,
        date=transaction.date,
        description=transaction.description,
        amount=transaction.amount,
        balance_after=transaction.balance_after,
        posting_ref=transaction.posting_ref,
        kind=_kind(transaction, fee_patterns),
    )


async def message_date(session: AsyncSession, conversation_id: int) -> date | None:
    created_at = await session.scalar(
        select(Conversation.created_at).where(Conversation.id == conversation_id)
    )
    return created_at.date() if created_at else None


async def chosen_fee(
    session: AsyncSession, conversation_id: int, patterns: list[str]
) -> TransactionView | None:
    row = await session.scalar(
        select(Transaction)
        .join(Conversation, Conversation.transaction_id == Transaction.id)
        .where(Conversation.id == conversation_id, fee_filter(patterns))
    )
    return _view(row, patterns) if row else None


async def fee_candidates(
    session: AsyncSession, member_id: int, first_day: date, last_day: date, patterns: list[str]
) -> list[TransactionView]:
    rows = await session.scalars(
        select(Transaction)
        .where(
            _member_sub_accounts(member_id),
            fee_filter(patterns),
            Transaction.date.between(first_day, last_day),
        )
        .order_by(Transaction.date, Transaction.posting_ref)
    )
    return [_view(row, patterns) for row in rows]


async def day_timeline(
    session: AsyncSession, sub_account_id: int, day: date, patterns: list[str]
) -> list[TransactionView]:
    rows = await session.scalars(
        select(Transaction)
        .where(Transaction.sub_account_id == sub_account_id, Transaction.date == day)
        .order_by(Transaction.posting_ref)
    )
    return [_view(row, patterns) for row in rows]


async def deposits_total(
    session: AsyncSession, sub_account_id: int, first_day: date, last_day: date
) -> Decimal:
    total = await session.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.sub_account_id == sub_account_id,
            Transaction.amount > 0,
            ~Transaction.description.icontains(REFUND_MARKER, autoescape=True),
            Transaction.date.between(first_day, last_day),
        )
    )
    return Decimal(total or 0)


async def refund_history(
    session: AsyncSession, member_id: int, first_day: date, last_day: date, patterns: list[str]
) -> list[TransactionView]:
    rows = await session.scalars(
        select(Transaction)
        .where(
            _member_sub_accounts(member_id),
            refund_filter(patterns),
            Transaction.date.between(first_day, last_day),
        )
        .order_by(Transaction.date.desc())
    )
    return [_view(row, patterns) for row in rows]
