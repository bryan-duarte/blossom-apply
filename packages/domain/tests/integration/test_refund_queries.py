from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from blossom.modules.policies.contract import RuleValues
from blossom.modules.refund_rules import queries
from blossom_testkit.ledger import Ledger, Posting

pytestmark = pytest.mark.anyio

PATTERNS = RuleValues().refundable_fee_descriptions
COURTESY_FEE = "Fee Withdrawal ; Courtesy Pay fee"
COURTESY_REFUND = "Courtesy Pay fee refund"
COURTESY_REVERSAL = "Courtesy Pay fee reversal"
WIRE_FEE = "Fee Withdrawal ; Wire transfer fee"
POWER_BILL = "Withdrawal Debit Card CITY POWER & LIGHT"
PAYCHECK = "Deposit ACH ACME LOGISTICS*PAYROLL"
FEE_DAY = date(2026, 12, 14)


async def test_fee_candidates_are_only_the_members_refundable_fees_in_the_window(
    core_admin_engine: AsyncEngine,
    agent_core_sessions: async_sessionmaker[AsyncSession],
    member_id: int,
) -> None:
    ledger = Ledger(core_admin_engine, member_id)
    checking = await ledger.open_checking()
    await ledger.post(checking, Posting(date(2026, 11, 1), COURTESY_FEE, Decimal("-35.00")))
    earlier_fee = await ledger.post(
        checking, Posting(date(2026, 12, 10), COURTESY_FEE, Decimal("-35.00"))
    )
    await ledger.post(checking, Posting(date(2026, 12, 12), COURTESY_REFUND, Decimal("35.00")))
    await ledger.post(checking, Posting(date(2026, 12, 13), COURTESY_REVERSAL, Decimal("35.00")))
    await ledger.post(checking, Posting(FEE_DAY, POWER_BILL, Decimal("-60.00")))
    fee_day_fee = await ledger.post(checking, Posting(FEE_DAY, COURTESY_FEE, Decimal("-35.00")))
    await ledger.post(checking, Posting(FEE_DAY, WIRE_FEE, Decimal("-15.00")))
    other_member = Ledger(core_admin_engine, member_id + 1)
    other_checking = await other_member.open_checking()
    await other_member.post(other_checking, Posting(FEE_DAY, COURTESY_FEE, Decimal("-35.00")))

    async with agent_core_sessions() as session:
        candidates = await queries.fee_candidates(
            session, member_id, date(2026, 12, 5), date(2026, 12, 15), PATTERNS
        )

    assert [(fee.id, fee.date, fee.amount, fee.kind) for fee in candidates] == [
        (earlier_fee, date(2026, 12, 10), Decimal("-35.00"), "fee"),
        (fee_day_fee, FEE_DAY, Decimal("-35.00"), "fee"),
    ]


async def test_the_fee_the_member_chose_is_found_only_when_it_is_a_refundable_fee(
    core_admin_engine: AsyncEngine,
    agent_core_sessions: async_sessionmaker[AsyncSession],
    member_id: int,
) -> None:
    ledger = Ledger(core_admin_engine, member_id)
    checking = await ledger.open_checking()
    payment = await ledger.post(checking, Posting(FEE_DAY, POWER_BILL, Decimal("-60.00")))
    fee = await ledger.post(checking, Posting(FEE_DAY, COURTESY_FEE, Decimal("-35.00")))
    sent_at = datetime(2026, 12, 14, 18, 30, tzinfo=UTC)
    about_the_fee = await ledger.message(sent_at, chosen_transaction_id=fee)
    about_the_payment = await ledger.message(sent_at, chosen_transaction_id=payment)

    async with agent_core_sessions() as session:
        chosen = await queries.chosen_fee(session, about_the_fee, PATTERNS)
        not_a_fee = await queries.chosen_fee(session, about_the_payment, PATTERNS)

    assert chosen is not None
    assert (chosen.id, chosen.sub_account_id) == (fee, checking)
    assert not_a_fee is None


async def test_the_day_timeline_holds_one_sub_account_and_one_day_in_posting_order(
    core_admin_engine: AsyncEngine,
    agent_core_sessions: async_sessionmaker[AsyncSession],
    member_id: int,
) -> None:
    ledger = Ledger(core_admin_engine, member_id)
    checking = await ledger.open_checking(Decimal("20.00"))
    savings = await ledger.open_checking(Decimal("500.00"))
    await ledger.post(checking, Posting(date(2026, 12, 13), PAYCHECK, Decimal("100.00")))
    await ledger.post(checking, Posting(FEE_DAY, POWER_BILL, Decimal("-60.00")))
    await ledger.post(checking, Posting(FEE_DAY, COURTESY_FEE, Decimal("-35.00")))
    await ledger.post(checking, Posting(FEE_DAY, PAYCHECK, Decimal("1400.00")))
    await ledger.post(savings, Posting(FEE_DAY, POWER_BILL, Decimal("-10.00")))

    async with agent_core_sessions() as session:
        timeline = await queries.day_timeline(session, checking, FEE_DAY, PATTERNS)

    assert [(entry.kind, entry.amount, entry.balance_after) for entry in timeline] == [
        ("payment", Decimal("-60.00"), Decimal("60.00")),
        ("fee", Decimal("-35.00"), Decimal("25.00")),
        ("deposit", Decimal("1400.00"), Decimal("1425.00")),
    ]


async def test_deposits_total_counts_money_in_but_not_refunds_or_other_days(
    core_admin_engine: AsyncEngine,
    agent_core_sessions: async_sessionmaker[AsyncSession],
    member_id: int,
) -> None:
    ledger = Ledger(core_admin_engine, member_id)
    checking = await ledger.open_checking()
    await ledger.post(checking, Posting(FEE_DAY, PAYCHECK, Decimal("1400.00")))
    await ledger.post(checking, Posting(FEE_DAY, "Deposit Mobile Check", Decimal("25.50")))
    await ledger.post(checking, Posting(FEE_DAY, COURTESY_REFUND, Decimal("35.00")))
    await ledger.post(checking, Posting(FEE_DAY, POWER_BILL, Decimal("-60.00")))
    await ledger.post(checking, Posting(date(2026, 12, 15), PAYCHECK, Decimal("900.00")))

    async with agent_core_sessions() as session:
        same_day = await queries.deposits_total(session, checking, FEE_DAY, FEE_DAY)
        nothing = await queries.deposits_total(
            session, checking, date(2026, 12, 1), date(2026, 12, 2)
        )

    assert same_day == Decimal("1425.50")
    assert nothing == Decimal("0")


async def test_refund_history_lists_the_members_fee_refunds_in_the_window_newest_first(
    core_admin_engine: AsyncEngine,
    agent_core_sessions: async_sessionmaker[AsyncSession],
    member_id: int,
) -> None:
    ledger = Ledger(core_admin_engine, member_id)
    checking = await ledger.open_checking()
    await ledger.post(checking, Posting(date(2025, 11, 30), COURTESY_REFUND, Decimal("35.00")))
    march = await ledger.post(
        checking, Posting(date(2026, 3, 2), COURTESY_REFUND, Decimal("35.00"))
    )
    august = await ledger.post(
        checking, Posting(date(2026, 8, 9), COURTESY_REFUND, Decimal("35.00"))
    )
    await ledger.post(checking, Posting(date(2026, 9, 1), PAYCHECK, Decimal("1400.00")))
    other_member = Ledger(core_admin_engine, member_id + 1)
    other_checking = await other_member.open_checking()
    await other_member.post(
        other_checking, Posting(date(2026, 5, 5), COURTESY_REFUND, Decimal("35.00"))
    )

    async with agent_core_sessions() as session:
        history = await queries.refund_history(
            session, member_id, date(2025, 12, 14), FEE_DAY, PATTERNS
        )

    assert [(refund.id, refund.kind) for refund in history] == [
        (august, "refund"),
        (march, "refund"),
    ]


async def test_the_message_date_is_the_day_the_member_wrote(
    core_admin_engine: AsyncEngine,
    agent_core_sessions: async_sessionmaker[AsyncSession],
    member_id: int,
) -> None:
    ledger = Ledger(core_admin_engine, member_id)
    conversation = await ledger.message(datetime(2026, 12, 14, 23, 50, tzinfo=UTC))

    async with agent_core_sessions() as session:
        written_on = await queries.message_date(session, conversation)
        unknown = await queries.message_date(session, -1)

    assert written_on == FEE_DAY
    assert unknown is None
