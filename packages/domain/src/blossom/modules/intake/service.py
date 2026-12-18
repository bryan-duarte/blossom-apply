from typing import Any
from uuid import UUID

from langsmith import traceable

from blossom.core.errors import Conflict
from blossom.core.logging import get_logger
from blossom.core.tracing import annotate
from blossom.modules.ai_usage.client import AiUsageClient, guardrail_usage, jev_usage
from blossom.modules.ai_usage.contract import AiStep
from blossom.modules.cases.client import CasesClient
from blossom.modules.cases.contract import CaseRecord, CaseStatus, NewCase
from blossom.modules.conversations.client import ConversationsClient
from blossom.modules.conversations.contract import OpenConversation
from blossom.modules.guardrails.client import GuardrailsClient
from blossom.modules.guardrails.contract import GuardrailVerdict
from blossom.modules.investigation.client import InvestigationClient
from blossom.modules.screening.client import ScreeningClient
from blossom.modules.screening.contract import (
    RISK_ORDER,
    RiskLevel,
    RiskReason,
    ScreeningResult,
    Topic,
)

AUTO_RUN_MIN_TOPIC_PROBABILITY = 0.7
SYSTEM_ACTOR_ID = "system"
UNCHECKED_SUBJECT = "Member message"

logger = get_logger(__name__)


def status_for(injection_detected: bool, screening: ScreeningResult) -> CaseStatus:
    is_other_topic = screening.topic is not None and screening.topic is not Topic.FEE_REFUND
    is_dangerous = injection_detected or screening.risk_level is RiskLevel.HIGH
    # Danger first: an attack must reach a person even when it is sorted as another topic.
    if is_dangerous:
        return CaseStatus.BLOCKED
    if is_other_topic:
        return CaseStatus.OUT_OF_SCOPE
    is_clear_fee_refund = (
        screening.topic is Topic.FEE_REFUND
        and screening.topic_probability >= AUTO_RUN_MIN_TOPIC_PROBABILITY
        and screening.risk_level is RiskLevel.LOW
    )
    return CaseStatus.READY if is_clear_fee_refund else CaseStatus.NEEDS_TRIAGE


def asked_about_a_fee(screening: ScreeningResult) -> ScreeningResult:
    # The member sent the message from a refundable fee's refund button, and the member API
    # accepts only a refundable fee as the link, so the topic is known. The risk reasons stay,
    # so a dangerous message is still blocked.
    return screening.model_copy(update={"topic": Topic.FEE_REFUND, "topic_probability": 1.0})


def attention_reason(status: CaseStatus, screening: ScreeningResult) -> str | None:
    if status in (CaseStatus.READY, CaseStatus.OUT_OF_SCOPE):
        return None
    strongest = max(screening.reasons, key=_severity, default=None)
    return strongest.reason_code if strongest else "topic_unclear"


def _severity(reason: RiskReason) -> int:
    return RISK_ORDER.index(reason.level)


def _conversation_ids_only(inputs: dict[str, Any]) -> dict[str, Any]:
    # The member text is not masked yet here, so the trace keeps only identifiers.
    conversation: OpenConversation = inputs["conversation"]
    return {
        "conversation_id": conversation.conversation_id,
        "asked_about_a_fee": conversation.transaction_id is not None,
    }


def _case_summary(case: CaseRecord | None) -> dict[str, Any]:
    if case is None:
        return {}
    return {
        "case_id": str(case.id),
        "status": case.status,
        "topic": case.topic,
        "risk_level": case.risk_level,
        "attention_reason_code": case.attention_reason_code,
    }


class IntakeService:
    def __init__(
        self,
        conversations: ConversationsClient,
        guardrails: GuardrailsClient,
        screening: ScreeningClient,
        cases: CasesClient,
        investigation: InvestigationClient,
        usage: AiUsageClient,
    ) -> None:
        self._conversations = conversations
        self._guardrails = guardrails
        self._screening = screening
        self._cases = cases
        self._investigation = investigation
        self._usage = usage

    async def process(self, conversation_id: int) -> None:
        """Safe to run again: when the case exists, it continues from where intake stopped."""
        case = await self._cases.find_by_conversation(conversation_id)
        if case is not None and case.intake_completed_at is not None:
            return
        conversation = await self._conversations.open_conversation(conversation_id)
        if conversation is None:
            return
        if case is None:
            case = await self._open_case(conversation)
        await self._finish_intake(case, conversation)

    @traceable(
        name="member-intake",
        tags=["intake"],
        process_inputs=_conversation_ids_only,
        process_outputs=_case_summary,
    )
    async def _open_case(self, conversation: OpenConversation) -> CaseRecord:
        verdict = await self._guardrails.check_input(conversation.member_text)
        subject_verdict = await self._guardrails.check_input(conversation.subject)
        masked_subject = subject_verdict.masked_text or UNCHECKED_SUBJECT
        screening = await self._screen(conversation, verdict)
        new_case = _new_case(conversation, verdict, masked_subject, screening)
        case, created = await self._cases.open(new_case)
        annotate(
            metadata={"case_id": str(case.id), "conversation_id": conversation.conversation_id}
        )
        if created:
            await self._record_usage(case.id, (verdict, subject_verdict), screening)
            logger.info("case_opened", extra={"case_id": str(case.id), "status": case.status})
        return case

    async def _finish_intake(self, case: CaseRecord, conversation: OpenConversation) -> None:
        # Each step is safe to repeat, so a failure anywhere is fixed by running intake again.
        if case.language:
            await self._conversations.set_language(conversation.first_message_id, case.language)
        if case.status is not CaseStatus.OUT_OF_SCOPE:
            await self._conversations.mark_in_review(conversation.conversation_id)
        if case.status is CaseStatus.READY and not await self._start_investigation(case.id):
            return
        await self._cases.mark_intake_completed(case.id)

    async def process_waiting(self) -> None:
        waiting_ids = await self._conversations.ids_waiting_for_bank()
        with_case = await self._cases.conversations_with_finished_intake(waiting_ids)
        for conversation_id in sorted(set(waiting_ids) - with_case):
            try:
                await self.process(conversation_id)
            except Exception:
                logger.exception("intake_failed", extra={"conversation_id": conversation_id})

    async def _start_investigation(self, case_id: UUID) -> bool:
        """False when the run did not start and a later intake must try again."""
        try:
            await self._investigation.start_run(case_id, actor_id=SYSTEM_ACTOR_ID)
        except Conflict as exc:
            logger.warning(
                "auto_run_not_started", extra={"case_id": str(case_id), "code": exc.code}
            )
        except Exception:
            logger.exception("auto_run_failed", extra={"case_id": str(case_id)})
            return False
        return True

    async def _screen(
        self, conversation: OpenConversation, verdict: GuardrailVerdict
    ) -> ScreeningResult | None:
        if verdict.status == "unavailable":
            return None
        screening = await self._screening.screen(verdict)
        if conversation.transaction_id is not None:
            return asked_about_a_fee(screening)
        return screening

    async def _record_usage(
        self,
        case_id: UUID,
        verdicts: tuple[GuardrailVerdict, ...],
        screening: ScreeningResult | None,
    ) -> None:
        for verdict in verdicts:
            if verdict.status == "checked":
                await self._usage.record(guardrail_usage(case_id, AiStep.INPUT_CHECK, verdict))
        if screening is not None and screening.jev_model is not None:
            await self._usage.record(
                jev_usage(
                    case_id,
                    AiStep.SCREENING,
                    screening.jev_model,
                    screening.cost_usd,
                    screening.latency_ms,
                )
            )


def _new_case(
    conversation: OpenConversation,
    verdict: GuardrailVerdict,
    masked_subject: str,
    screening: ScreeningResult | None,
) -> NewCase:
    base = {
        "conversation_id": conversation.conversation_id,
        "member_id": conversation.member_id,
        "subject": masked_subject,
        "account_last4": conversation.account_last4,
    }
    if screening is None:
        return NewCase(
            **base,
            status=CaseStatus.NEEDS_TRIAGE,
            attention_reason_code="guardrails_unavailable",
        )
    status = status_for(verdict.injection_detected, screening)
    return NewCase(
        **base,
        status=status,
        topic=screening.topic,
        topic_probability=screening.topic_probability,
        injection_detected=verdict.injection_detected,
        risk_level=screening.risk_level,
        risk_reasons=screening.reasons,
        masked_body=verdict.masked_text,
        language=screening.language,
        pii_findings=verdict.pii,
        attention_reason_code=attention_reason(status, screening),
        jev_model=screening.jev_model,
    )
