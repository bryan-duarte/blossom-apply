from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import func, insert, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from blossom.core.messages import message_for
from blossom.modules.refund_requests.contract import (
    OPEN_STATUSES,
    CheckView,
    CitationView,
    LockedRequest,
    Recommendation,
    RefundProposal,
    RefundRequestView,
    RequestStatus,
    StandingView,
)
from blossom.modules.refund_requests.models import (
    RefundRequest,
    RefundRequestCheck,
    RefundRequestCitation,
    RefundRequestEvidence,
)
from blossom.modules.refund_rules.contract import (
    RefundFacts,
    RuleEffect,
    RuleEvaluation,
    TransactionView,
)

AGENT_WRITER_ROLE = "agent_writer"


def _check_rows(request_id: UUID, checks: list[CheckView]) -> list[dict[str, Any]]:
    return [
        {
            "refund_request_id": request_id,
            "source": check.source,
            "check_id": check.check_id,
            "effect": check.effect,
            "reason_code": check.reason_code,
            "requires_supervisor": check.requires_supervisor,
        }
        for check in checks
    ]


def _evidence_rows(request_id: UUID, timeline: list[TransactionView]) -> list[dict[str, Any]]:
    return [
        {
            "refund_request_id": request_id,
            "ordinal": ordinal,
            "transaction_id": entry.id,
            "kind": entry.kind,
            "posted_on": entry.date,
            "description": entry.description,
            "amount": entry.amount,
            "balance_after": entry.balance_after,
            "posting_ref": entry.posting_ref,
        }
        for ordinal, entry in enumerate(timeline)
    ]


def _check_view(row: RefundRequestCheck) -> CheckView:
    return CheckView.model_validate(
        {
            "source": row.source,
            "check_id": row.check_id,
            "effect": row.effect,
            "reason_code": row.reason_code,
            "requires_supervisor": row.requires_supervisor,
            "message": message_for(row.reason_code) if row.reason_code else None,
        }
    )


def _transaction(row: RefundRequestEvidence, sub_account_id: int | None) -> TransactionView:
    return TransactionView.model_validate(
        {
            "id": row.transaction_id,
            "sub_account_id": sub_account_id or 0,
            "date": row.posted_on,
            "description": row.description,
            "amount": row.amount,
            "balance_after": row.balance_after,
            "posting_ref": row.posting_ref,
            "kind": row.kind,
        }
    )


class RefundRequestsRepository:
    def __init__(self, reader_sessions: async_sessionmaker[AsyncSession]) -> None:
        self._reader_sessions = reader_sessions

    async def insert_as_agent(
        self,
        session: AsyncSession,
        proposal: RefundProposal,
        facts: RefundFacts,
        evaluation: RuleEvaluation,
        citations: list[CitationView],
        checks: list[CheckView],
    ) -> UUID:
        request_id = uuid4()
        is_refund = proposal.recommendation is Recommendation.REFUND
        await session.execute(text(f"SET LOCAL ROLE {AGENT_WRITER_ROLE}"))
        await session.execute(
            insert(RefundRequest).values(
                id=request_id,
                case_id=proposal.case_id,
                run_id=proposal.run_id,
                status=RequestStatus.PENDING_REVIEW,
                recommendation=proposal.recommendation,
                amount=facts.refund_amount if is_refund else 0,
                sub_account_id=facts.sub_account_id,
                fee_transaction_ids=[fee.id for fee in facts.fees],
                rules_version=evaluation.rules_version,
                verdict=evaluation.verdict,
                requires_supervisor=is_refund and evaluation.requires_supervisor,
                agent_confidence=proposal.agent_confidence,
                summary=proposal.summary,
                draft_reply=proposal.draft_reply,
                facts=facts.model_dump(mode="json"),
            )
        )
        if facts.day_timeline:
            await session.execute(
                insert(RefundRequestEvidence),
                _evidence_rows(request_id, facts.day_timeline),
            )
        if citations:
            await session.execute(
                insert(RefundRequestCitation),
                [
                    {"refund_request_id": request_id, **citation.model_dump()}
                    for citation in citations
                ],
            )
        await session.execute(insert(RefundRequestCheck), _check_rows(request_id, checks))
        return request_id

    async def request_id_for_run(self, run_id: UUID) -> UUID | None:
        async with self._reader_sessions() as session:
            return await session.scalar(
                select(RefundRequest.id).where(RefundRequest.run_id == run_id)
            )

    async def latest_id_for_case(self, case_id: UUID) -> UUID | None:
        async with self._reader_sessions() as session:
            return await session.scalar(
                select(RefundRequest.id)
                .where(RefundRequest.case_id == case_id)
                .order_by(RefundRequest.created_at.desc())
                .limit(1)
            )

    async def supersede_open(self, session: AsyncSession, case_id: UUID) -> None:
        await session.execute(
            update(RefundRequest)
            .where(RefundRequest.case_id == case_id, RefundRequest.status.in_(OPEN_STATUSES))
            .values(
                status=RequestStatus.SUPERSEDED,
                version=RefundRequest.version + 1,
                updated_at=func.now(),
            )
        )

    async def has_approved(self, session: AsyncSession, case_id: UUID) -> bool:
        approved_id = await session.scalar(
            select(RefundRequest.id)
            .where(
                RefundRequest.case_id == case_id,
                RefundRequest.status == RequestStatus.APPROVED,
                # An approved decline must not block a re-investigation of the case.
                RefundRequest.recommendation == Recommendation.REFUND,
            )
            .limit(1)
        )
        return approved_id is not None

    async def view(self, request_id: UUID, active_rules_version: int) -> RefundRequestView | None:
        async with self._reader_sessions() as session:
            request = await session.get(RefundRequest, request_id)
            if request is None:
                return None
            evidence = await session.scalars(
                select(RefundRequestEvidence)
                .where(RefundRequestEvidence.refund_request_id == request_id)
                .order_by(RefundRequestEvidence.ordinal)
            )
            citations = await session.scalars(
                select(RefundRequestCitation).where(
                    RefundRequestCitation.refund_request_id == request_id
                )
            )
            checks = list(
                await session.scalars(
                    select(RefundRequestCheck)
                    .where(RefundRequestCheck.refund_request_id == request_id)
                    .order_by(RefundRequestCheck.id)
                )
            )
        facts = RefundFacts.model_validate(request.facts)
        return RefundRequestView(
            id=request.id,
            case_id=request.case_id,
            status=RequestStatus(request.status),
            recommendation=Recommendation(request.recommendation),
            amount=request.amount,
            fees=facts.fees,
            timeline=[_transaction(row, request.sub_account_id) for row in evidence],
            refund_history=facts.refund_history,
            standing=StandingView(
                has_unpaid_debts=facts.unpaid_debts > 0,
                fraud_flag=facts.fraud_flag,
                refunds_last_12_months=facts.refunds_last_12_months,
            ),
            rule_verdict=RuleEffect(request.verdict),
            rule_results=[_check_view(row) for row in checks if row.source == "rule"],
            rules_version=request.rules_version,
            rules_changed_since=active_rules_version > request.rules_version,
            citations=[
                CitationView(
                    chunk_id=row.chunk_id,
                    document_title=row.document_title,
                    heading=row.heading,
                    quote=row.quote,
                )
                for row in citations
            ],
            checks=[_check_view(row) for row in checks if row.source != "rule"],
            summary=request.summary,
            draft_reply=request.draft_reply,
            final_reply=request.final_reply,
            requires_supervisor=request.requires_supervisor,
            agent_confidence=float(request.agent_confidence),
            version=request.version,
            created_at=request.created_at,
        )

    async def lock_latest(self, session: AsyncSession, case_id: UUID) -> LockedRequest | None:
        request = await session.scalar(
            select(RefundRequest)
            .where(RefundRequest.case_id == case_id)
            .order_by(RefundRequest.created_at.desc())
            .limit(1)
            .with_for_update()
        )
        if request is None:
            return None
        return LockedRequest.model_validate(request, from_attributes=True)

    async def set_status(
        self,
        session: AsyncSession,
        request_id: UUID,
        expected_version: int,
        status: RequestStatus,
        final_reply: str,
    ) -> bool:
        new_version = await session.scalar(
            update(RefundRequest)
            .where(RefundRequest.id == request_id, RefundRequest.version == expected_version)
            .values(
                status=status,
                final_reply=final_reply,
                version=RefundRequest.version + 1,
                updated_at=func.now(),
            )
            .returning(RefundRequest.version)
        )
        return new_version is not None

    async def open_amounts(self, case_ids: list[UUID]) -> dict[UUID, Decimal]:
        async with self._reader_sessions() as session:
            rows = await session.execute(
                select(RefundRequest.case_id, RefundRequest.amount).where(
                    RefundRequest.case_id.in_(case_ids),
                    RefundRequest.status.in_(OPEN_STATUSES),
                )
            )
            return {row.case_id: row.amount for row in rows}
