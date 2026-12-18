"""Put the two e2e cases back to a fresh draft that waits for a decision. Safe to run again.

Each case is a $35 Courtesy Pay fee with a same-day paycheck, a refund request that waits for
review, its evidence, one citation and passed checks. No API key is needed: no model runs.
"""

import asyncio
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import delete, insert, or_, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine

from blossom.core.db.core_schema import Account, Conversation, Message, SubAccount, Transaction
from blossom.core.settings import MigrationSettings
from blossom.modules.ai_usage.models import AiUsageRow
from blossom.modules.audit.models import AuditEvent
from blossom.modules.cases.models import Case
from blossom.modules.decisions.models import Decision
from blossom.modules.eval_feedback.models import EvalCandidate
from blossom.modules.investigation.models import AgentRun
from blossom.modules.policies.models import PolicyChunk
from blossom.modules.refund_requests.models import (
    RefundRequest,
    RefundRequestCheck,
    RefundRequestCitation,
    RefundRequestEvidence,
)
from blossom.modules.refund_rules.contract import RefundFacts, TransactionView
from blossom.modules.refunds.models import MemberReply, RefundedFee, RefundOutbox
from blossom.modules.run_events.models import RunEventRow

CORE_DATABASE = "blossom_core"
OPS_DATABASE = "blossom_ops"
MEMBER_ID = 330
ACCOUNT_ID = 790
CREDIT_UNION_ID = 7
OPENING_BALANCE = Decimal("20.00")
FEE_AMOUNT = Decimal("-35.00")
RULE_IDS = ("R01", "R02", "R03", "R04", "R05", "R06", "R07", "R08")
CITED_HEADING = "Same-day deposits"
SUBJECT = "Fee on payday"
BODY = (
    "I was charged a $35 Courtesy Pay fee, but my paycheck came in that same day. "
    "Can you refund it?"
)
DRAFT_REPLY = (
    "Good news: the $35.00 Courtesy Pay fee is refunded, because your paycheck arrived the same "
    "day. You will see the money in your account within one business day."
)


@dataclass(frozen=True)
class E2eCase:
    case_id: UUID
    run_id: UUID
    request_id: UUID
    conversation_id: int
    message_id: int
    sub_account_id: int
    first_transaction_id: int
    fee_day: date


CASES = (
    E2eCase(
        case_id=UUID("e2e00000-0000-4000-8000-000000000001"),
        run_id=UUID("e2e00000-0000-4000-8000-000000000011"),
        request_id=UUID("e2e00000-0000-4000-8000-000000000021"),
        conversation_id=5990,
        message_id=9990,
        sub_account_id=1990,
        first_transaction_id=99101,
        fee_day=date(2026, 12, 14),
    ),
    E2eCase(
        case_id=UUID("e2e00000-0000-4000-8000-000000000002"),
        run_id=UUID("e2e00000-0000-4000-8000-000000000012"),
        request_id=UUID("e2e00000-0000-4000-8000-000000000022"),
        conversation_id=5991,
        message_id=9991,
        sub_account_id=1991,
        first_transaction_id=99111,
        fee_day=date(2026, 12, 15),
    ),
)
CASE_IDS = [e2e_case.case_id for e2e_case in CASES]
SUB_ACCOUNT_IDS = [e2e_case.sub_account_id for e2e_case in CASES]


def day_postings(e2e_case: E2eCase) -> list[TransactionView]:
    day = e2e_case.fee_day
    entries = (
        ("payment", "Withdrawal Debit Card CITY POWER & LIGHT", Decimal("-60.00")),
        ("fee", "Fee Withdrawal ; Courtesy Pay fee", FEE_AMOUNT),
        ("deposit", "Deposit ACH ACME LOGISTICS*PAYROLL", Decimal("1400.00")),
    )
    postings, balance = [], OPENING_BALANCE
    for order, (kind, description, amount) in enumerate(entries):
        balance += amount
        postings.append(
            TransactionView(
                id=e2e_case.first_transaction_id + order,
                sub_account_id=e2e_case.sub_account_id,
                date=day,
                description=description,
                amount=amount,
                balance_after=balance,
                posting_ref=f"{day:%Y%m%d}-{order * 5:04d}",
                kind=kind,  # type: ignore[arg-type]
            )
        )
    return postings


def message_time(e2e_case: E2eCase) -> datetime:
    return datetime.combine(e2e_case.fee_day, time(18, 30), tzinfo=UTC)


async def reset_core(connection: AsyncConnection) -> None:
    """A refund that the worker posted adds a transaction and a reply; both go."""
    seeded_ids = [posting.id for e2e_case in CASES for posting in day_postings(e2e_case)]
    posted_by_worker = select(Transaction.id).where(
        Transaction.sub_account_id.in_(SUB_ACCOUNT_IDS), Transaction.id.not_in(seeded_ids)
    )
    await connection.execute(
        text("DELETE FROM mock_refunds WHERE transaction_id = ANY(:ids)"),
        {"ids": list(await connection.scalars(posted_by_worker))},
    )
    conversation_ids = [e2e_case.conversation_id for e2e_case in CASES]
    await connection.execute(delete(Message).where(Message.conversation_id.in_(conversation_ids)))
    await connection.execute(delete(Conversation).where(Conversation.id.in_(conversation_ids)))
    await connection.execute(
        delete(Transaction).where(Transaction.sub_account_id.in_(SUB_ACCOUNT_IDS))
    )
    await connection.execute(delete(SubAccount).where(SubAccount.id.in_(SUB_ACCOUNT_IDS)))
    await connection.execute(delete(Account).where(Account.id == ACCOUNT_ID))


async def seed_core(connection: AsyncConnection) -> None:
    await connection.execute(
        insert(Account).values(
            id=ACCOUNT_ID,
            member_id=MEMBER_ID,
            credit_union_id=CREDIT_UNION_ID,
            account_number="8849790",
            is_primary=False,
        )
    )
    for e2e_case in CASES:
        postings = day_postings(e2e_case)
        closing_balance = postings[-1].balance_after
        await connection.execute(
            insert(SubAccount).values(
                id=e2e_case.sub_account_id,
                account_id=ACCOUNT_ID,
                type="CHECKING",
                name="E2E Checking",
                balance=closing_balance,
                available=closing_balance,
            )
        )
        await connection.execute(
            insert(Transaction),
            [posting.model_dump(exclude={"kind"}) for posting in postings],
        )
        await connection.execute(
            insert(Conversation).values(
                id=e2e_case.conversation_id,
                member_id=MEMBER_ID,
                subject=SUBJECT,
                status="read_by_bank",
                created_at=message_time(e2e_case),
                transaction_id=postings[1].id,
            )
        )
        await connection.execute(
            insert(Message).values(
                id=e2e_case.message_id,
                conversation_id=e2e_case.conversation_id,
                author_id=str(MEMBER_ID),
                body=BODY,
                language="en",
                created_at=message_time(e2e_case),
            )
        )


async def reset_ops(connection: AsyncConnection) -> None:
    request_ids = [e2e_case.request_id for e2e_case in CASES]
    refund_ids = select(RefundOutbox.id).where(RefundOutbox.case_id.in_(CASE_IDS))
    await connection.execute(delete(RefundedFee).where(RefundedFee.refund_id.in_(refund_ids)))
    entity_ids = [str(entity_id) for entity_id in [*CASE_IDS, *request_ids]]
    await connection.execute(delete(AuditEvent).where(AuditEvent.entity_id.in_(entity_ids)))
    for table in (EvalCandidate, Decision, RefundOutbox, MemberReply):
        await connection.execute(delete(table).where(table.case_id.in_(CASE_IDS)))
    for child in (RefundRequestEvidence, RefundRequestCitation, RefundRequestCheck):
        await connection.execute(delete(child).where(child.refund_request_id.in_(request_ids)))
    await connection.execute(
        delete(RefundRequest).where(
            or_(RefundRequest.case_id.in_(CASE_IDS), RefundRequest.id.in_(request_ids))
        )
    )
    await connection.execute(delete(AiUsageRow).where(AiUsageRow.case_id.in_(CASE_IDS)))
    run_ids = select(AgentRun.id).where(AgentRun.case_id.in_(CASE_IDS))
    await connection.execute(delete(RunEventRow).where(RunEventRow.run_id.in_(run_ids)))
    await connection.execute(delete(AgentRun).where(AgentRun.case_id.in_(CASE_IDS)))
    await connection.execute(delete(Case).where(Case.id.in_(CASE_IDS)))


def facts_of(e2e_case: E2eCase) -> dict[str, Any]:
    postings = day_postings(e2e_case)
    facts = RefundFacts(
        member_id=MEMBER_ID,
        message_date=e2e_case.fee_day,
        fee_day=e2e_case.fee_day,
        fees=[postings[1]],
        fee_days_in_window=1,
        day_timeline=postings,
        payments_before_fee_total=Decimal("60.00"),
        balance_before_payments=OPENING_BALANCE,
        same_day_deposits_total=Decimal("1400.00"),
        refund_history=[],
        unpaid_debts=Decimal(0),
        fraud_flag=False,
        risk_level="low",  # type: ignore[arg-type]
        agent_confidence=0.92,
    )
    return facts.model_dump(mode="json")


async def seed_ops(connection: AsyncConnection) -> None:
    cited_chunk = (
        await connection.execute(
            select(PolicyChunk.id, PolicyChunk.content).where(PolicyChunk.heading == CITED_HEADING)
        )
    ).first()
    now = datetime.now(UTC)
    for e2e_case in CASES:
        postings = day_postings(e2e_case)
        await connection.execute(
            insert(Case).values(
                id=e2e_case.case_id,
                conversation_id=e2e_case.conversation_id,
                member_id=MEMBER_ID,
                subject=SUBJECT,
                account_last4="9790",
                status="awaiting_decision",
                topic="fee_refund",
                topic_probability=Decimal("0.980"),
                injection_detected=False,
                risk_level="low",
                risk_reasons=[],
                masked_body=BODY,
                language="en",
                pii_findings=[],
                intake_completed_at=now,
            )
        )
        await connection.execute(
            insert(AgentRun).values(
                id=e2e_case.run_id,
                case_id=e2e_case.case_id,
                thread_id=e2e_case.run_id,
                kind="investigation",
                status="succeeded",
                actor_id="system",
                lease_expires_at=now,
                finished_at=now,
            )
        )
        await connection.execute(
            insert(RefundRequest).values(
                id=e2e_case.request_id,
                case_id=e2e_case.case_id,
                run_id=e2e_case.run_id,
                status="pending_review",
                recommendation="refund",
                amount=-FEE_AMOUNT,
                sub_account_id=e2e_case.sub_account_id,
                fee_transaction_ids=[postings[1].id],
                rules_version=1,
                verdict="pass",
                requires_supervisor=False,
                agent_confidence=Decimal("0.920"),
                summary="The paycheck posted the same day as the fee and covered the payment.",
                draft_reply=DRAFT_REPLY,
                facts=facts_of(e2e_case),
            )
        )
        await connection.execute(
            insert(RefundRequestEvidence),
            [
                {
                    "refund_request_id": e2e_case.request_id,
                    "ordinal": order,
                    "transaction_id": posting.id,
                    "kind": posting.kind,
                    "posted_on": posting.date,
                    "description": posting.description,
                    "amount": posting.amount,
                    "balance_after": posting.balance_after,
                    "posting_ref": posting.posting_ref,
                }
                for order, posting in enumerate(postings)
            ],
        )
        if cited_chunk is not None:
            await connection.execute(
                insert(RefundRequestCitation).values(
                    refund_request_id=e2e_case.request_id,
                    chunk_id=cited_chunk.id,
                    document_title="Courtesy Pay and overdraft rules",
                    heading=CITED_HEADING,
                    quote=cited_chunk.content.split("\n")[0][:400],
                )
            )
        await connection.execute(
            insert(RefundRequestCheck),
            [
                {
                    "refund_request_id": e2e_case.request_id,
                    "source": "rule",
                    "check_id": rule_id,
                    "effect": "pass",
                    "requires_supervisor": False,
                }
                for rule_id in RULE_IDS
            ]
            + [
                {
                    "refund_request_id": e2e_case.request_id,
                    "source": "evidence_check",
                    "check_id": "evidence_check",
                    "effect": "pass",
                    "requires_supervisor": False,
                }
            ],
        )


async def main() -> None:
    admin_url = make_url(str(MigrationSettings().admin_database_url))
    core = create_async_engine(
        admin_url.set(drivername="postgresql+asyncpg", database=CORE_DATABASE)
    )
    ops = create_async_engine(admin_url.set(drivername="postgresql+asyncpg", database=OPS_DATABASE))
    try:
        async with ops.begin() as connection:
            await reset_ops(connection)
        async with core.begin() as connection:
            await reset_core(connection)
            await seed_core(connection)
        async with ops.begin() as connection:
            await seed_ops(connection)
    finally:
        await core.dispose()
        await ops.dispose()


if __name__ == "__main__":
    asyncio.run(main())
