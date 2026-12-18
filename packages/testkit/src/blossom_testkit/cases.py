"""Put a case whose refund request waits for a staff decision in the ops test database."""

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncEngine

from blossom.modules.cases.models import Case
from blossom.modules.investigation.models import AgentRun
from blossom.modules.refund_requests.models import RefundRequest

DRAFT_REPLY = "Good news: the $35.00 Courtesy Pay fee is refunded."
FIRST_REQUEST_VERSION = 1


@dataclass(frozen=True)
class WaitingRequest:
    case_id: UUID
    request_id: UUID
    version: int
    draft_reply: str


async def seed_request_awaiting_decision(
    engine: AsyncEngine,
    member_id: int,
    conversation_id: int,
    amount: Decimal,
    fee_transaction_id: int,
) -> WaitingRequest:
    case_id, run_id, request_id = uuid4(), uuid4(), uuid4()
    now = datetime.now(UTC)
    async with engine.begin() as connection:
        await connection.execute(
            insert(Case).values(
                id=case_id,
                conversation_id=conversation_id,
                member_id=member_id,
                subject="Fee on payday",
                account_last4="0001",
                status="awaiting_decision",
                topic="fee_refund",
                topic_probability=Decimal("0.980"),
                injection_detected=False,
                risk_level="low",
                risk_reasons=[],
                masked_body="I was charged a fee on payday.",
                language="en",
                pii_findings=[],
                intake_completed_at=now,
            )
        )
        await connection.execute(
            insert(AgentRun).values(
                id=run_id,
                case_id=case_id,
                thread_id=run_id,
                kind="investigation",
                status="succeeded",
                actor_id="system",
                lease_expires_at=now,
                finished_at=now,
            )
        )
        await connection.execute(
            insert(RefundRequest).values(
                id=request_id,
                case_id=case_id,
                run_id=run_id,
                status="pending_review",
                recommendation="refund",
                amount=amount,
                sub_account_id=1,
                fee_transaction_ids=[fee_transaction_id],
                rules_version=1,
                verdict="pass",
                requires_supervisor=False,
                agent_confidence=Decimal("0.920"),
                summary="The paycheck posted the same day as the fee.",
                draft_reply=DRAFT_REPLY,
                facts={},
            )
        )
    return WaitingRequest(
        case_id=case_id,
        request_id=request_id,
        version=FIRST_REQUEST_VERSION,
        draft_reply=DRAFT_REPLY,
    )
