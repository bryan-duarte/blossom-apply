import base64
import binascii
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from blossom.core.messages import message_for
from blossom.modules.ai_usage.client import AiUsageClient
from blossom.modules.cases.contract import (
    CasePage,
    CaseRecord,
    CaseStatus,
    CaseSummary,
    NewCase,
    QueueCursor,
    ReasonView,
    ScreeningView,
)
from blossom.modules.cases.detail import CaseDetail
from blossom.modules.cases.errors import CaseNotFound, InvalidQueueCursor
from blossom.modules.cases.repository import CasesRepository
from blossom.modules.cases.state import transition
from blossom.modules.decisions.client import DecisionViews
from blossom.modules.investigation.client import RunSummaries
from blossom.modules.refund_requests.client import RefundRequestReader


def member_label(case: CaseRecord) -> str:
    if case.account_last4 is None:
        return "Member account"
    return f"Account ••{case.account_last4}"


def summary_of(case: CaseRecord) -> CaseSummary:
    return CaseSummary(
        id=case.id,
        member_label=member_label(case),
        subject=case.subject,
        status=case.status,
        risk_level=case.risk_level,
        waiting_since=case.created_at,
    )


def _encode_cursor(cursor: QueueCursor) -> str:
    return base64.urlsafe_b64encode(cursor.model_dump_json().encode()).decode()


def _decode_cursor(raw: str) -> QueueCursor:
    try:
        return QueueCursor.model_validate_json(base64.urlsafe_b64decode(raw.encode()))
    except (ValueError, binascii.Error) as exc:
        raise InvalidQueueCursor() from exc


def screening_of(case: CaseRecord) -> ScreeningView:
    return ScreeningView(
        topic=case.topic,
        topic_probability=case.topic_probability,
        risk_level=case.risk_level,
        injection_detected=case.injection_detected,
        reasons=[
            ReasonView(code=reason.reason_code, message=message_for(reason.reason_code))
            for reason in case.risk_reasons
        ],
        personal_data_masked=sorted({finding.entity_type for finding in case.pii_findings}),
    )


class CasesService:
    def __init__(
        self,
        repository: CasesRepository,
        runs: RunSummaries,
        requests: RefundRequestReader,
        decisions: DecisionViews,
        usage: AiUsageClient,
    ) -> None:
        self._repository = repository
        self._runs = runs
        self._requests = requests
        self._decisions = decisions
        self._usage = usage

    async def open(self, new_case: NewCase) -> tuple[CaseRecord, bool]:
        return await self._repository.insert_once(new_case)

    async def conversations_with_finished_intake(self, conversation_ids: list[int]) -> set[int]:
        if not conversation_ids:
            return set()
        return await self._repository.conversation_ids_with_finished_intake(conversation_ids)

    async def find_by_conversation(self, conversation_id: int) -> CaseRecord | None:
        return await self._repository.find_by_conversation(conversation_id)

    async def mark_intake_completed(self, case_id: UUID) -> None:
        await self._repository.mark_intake_completed(case_id)

    async def find(self, case_id: UUID) -> CaseRecord | None:
        return await self._repository.find(case_id)

    async def queue(self, include_resolved: bool, cursor: str | None, limit: int) -> CasePage:
        after = _decode_cursor(cursor) if cursor else None
        rows = await self._repository.queue(include_resolved, after, limit + 1)
        page, more = rows[:limit], len(rows) > limit
        amounts = await self._requests.open_amounts([case.id for case, _ in page])
        next_cursor = None
        if more:
            last, rank = page[-1]
            next_cursor = _encode_cursor(
                QueueCursor(rank=rank, created_at=last.created_at, id=last.id)
            )
        return CasePage(
            items=[
                summary_of(case).model_copy(update={"amount_in_question": amounts.get(case.id)})
                for case, _ in page
            ],
            next_cursor=next_cursor,
            counts=await self._repository.open_counts(),
        )

    async def detail(self, case_id: UUID, include_out_of_scope: bool = False) -> CaseDetail:
        """Staff see only review-scope cases; the eval harness also reads the ones that
        screening sent out of scope, to score that outcome."""
        if include_out_of_scope:
            case = await self._repository.find(case_id)
        else:
            case = await self._repository.find_in_scope(case_id)
        if case is None:
            raise CaseNotFound()
        attention_code = case.attention_reason_code
        return CaseDetail(
            **summary_of(case).model_dump(),
            masked_message=case.masked_body,
            language=case.language,
            screening=screening_of(case),
            attention_reason=message_for(attention_code) if attention_code else None,
            latest_run=await self._runs.latest_for_case(case_id),
            refund_request=await self._requests.view(case_id),
            decisions=await self._decisions.list_for_case(case_id),
            ai_usage=await self._usage.summary_for_case(case_id),
        )

    async def hold(self, session: AsyncSession, case_id: UUID) -> CaseRecord | None:
        return await self._repository.hold(session, case_id)

    async def lock(self, session: AsyncSession, case_id: UUID) -> CaseRecord | None:
        return await self._repository.lock(session, case_id)

    async def move(
        self,
        session: AsyncSession,
        case_id: UUID,
        target: CaseStatus,
        attention_reason_code: str | None = None,
    ) -> CaseRecord:
        case = await self._repository.lock(session, case_id)
        if case is None:
            raise CaseNotFound()
        if case.status is target:
            if attention_reason_code is not None:
                await self._repository.set_attention(session, case_id, attention_reason_code)
            return case
        await transition(session, case_id, case.status, target, case.version, attention_reason_code)
        return case
