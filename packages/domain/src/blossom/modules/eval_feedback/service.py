from datetime import timedelta
from uuid import UUID

from blossom.core.actor import Actor, ActorRole
from blossom.core.errors import Forbidden
from blossom.core.logging import get_logger
from blossom.core.messages import message_for
from blossom.modules.ai_usage.client import AiUsageClient, TokenCounts, anthropic_usage
from blossom.modules.ai_usage.contract import AiStep, NewAiUsage
from blossom.modules.cases.client import CasesClient
from blossom.modules.eval_feedback.contract import CandidateStatus, CandidateView, Verdict
from blossom.modules.eval_feedback.drafter import GoldenCaseDrafter
from blossom.modules.eval_feedback.errors import (
    CandidateNotFound,
    CandidateNotReviewable,
    DrafterUnavailable,
)
from blossom.modules.eval_feedback.repository import EvalCandidatesRepository
from blossom.modules.eval_feedback.schemas import DraftJob, DraftOutcome
from blossom.modules.eval_feedback.world import case_input_or_none, golden_case, posting_refs
from blossom.modules.refund_requests.client import RefundRequestReader
from blossom.prompts.eval_feedback.golden_case_drafter_prompt import GoldenCaseDrafterPrompt

MAX_DRAFT_ATTEMPTS = 3
FIRST_RETRY_DELAY = timedelta(seconds=30)

logger = get_logger(__name__)


def retry_delay(attempts: int) -> timedelta:
    backoff_factor: int = 2 ** (attempts - 1)
    return FIRST_RETRY_DELAY * backoff_factor


class EvalFeedbackService:
    def __init__(
        self,
        repository: EvalCandidatesRepository,
        cases: CasesClient,
        requests: RefundRequestReader,
        drafter: GoldenCaseDrafter,
        usage: AiUsageClient,
    ) -> None:
        self._repository = repository
        self._cases = cases
        self._requests = requests
        self._drafter = drafter
        self._usage = usage

    async def draft_next(self) -> bool:
        """Drafts one queued candidate. False when there is none to draft, or no model."""
        if not self._drafter.is_configured:
            return False
        job = await self._repository.lease_next(MAX_DRAFT_ATTEMPTS)
        if job is None:
            return False
        try:
            await self._draft(job)
        except Exception:
            logger.exception("eval_draft_crashed", extra={"candidate_id": str(job.id)})
            await self._retry_or_give_up(job, "draft_crashed")
        return True

    async def pending(self) -> list[CandidateView]:
        return await self._repository.with_status(CandidateStatus.PENDING_REVIEW)

    async def resolve(self, actor: Actor, candidate_id: UUID, verdict: Verdict) -> CandidateView:
        if actor.role is not ActorRole.SUPERVISOR:
            raise Forbidden("supervisor_only")
        resolved = await self._repository.resolve(candidate_id, verdict, actor.id)
        if resolved is not None:
            logger.info(
                "eval_candidate_resolved",
                extra={"candidate_id": str(candidate_id), "verdict": verdict},
            )
            return resolved
        if await self._repository.find(candidate_id) is None:
            raise CandidateNotFound()
        raise CandidateNotReviewable()

    async def accepted_for_export(self) -> list[CandidateView]:
        return await self._repository.accepted_not_exported()

    async def mark_exported(self, candidate_ids: list[UUID]) -> None:
        if candidate_ids:
            await self._repository.mark_exported(candidate_ids)

    async def _draft(self, job: DraftJob) -> None:
        case = await self._cases.find(job.case_id)
        request = await self._requests.view_by_id(job.refund_request_id)
        if case is None or request is None:
            await self._repository.give_up(job.id, "case_missing")
            return
        refs = posting_refs(request)
        if case_input_or_none(case, request, refs) is None:
            await self._repository.give_up(job.id, "world_invalid")
            return
        prompt = GoldenCaseDrafterPrompt(
            kind=job.kind,
            reason=message_for(job.reason_code) if job.reason_code else None,
            note=job.note,
            eval_note=job.eval_note,
            request=request,
            refs=refs,
            final_reply=job.final_reply,
            language=case.language or "en",
        )
        try:
            outcome = await self._drafter.draft(prompt.prompt_str)
        except DrafterUnavailable as exc:
            logger.warning(
                "eval_draft_unavailable", extra={"candidate_id": str(job.id), "error": str(exc)}
            )
            await self._retry_or_give_up(job, "drafter_unavailable")
            return
        await self._usage.record(_usage_row(job.case_id, outcome))
        golden = golden_case(job, case, request, refs, outcome.draft) if outcome.draft else None
        if golden is None or outcome.draft is None:
            await self._retry_or_give_up(job, "invalid_draft")
            return
        await self._repository.save_draft(
            job.id, golden.model_dump(mode="json"), outcome.draft.rationale, outcome.model
        )
        logger.info("eval_candidate_drafted", extra={"candidate_id": str(job.id)})

    async def _retry_or_give_up(self, job: DraftJob, error_code: str) -> None:
        if job.attempts >= MAX_DRAFT_ATTEMPTS:
            logger.warning(
                "eval_draft_failed",
                extra={"candidate_id": str(job.id), "error_code": error_code},
            )
            await self._repository.give_up(job.id, error_code)
            return
        await self._repository.retry_later(job.id, error_code, retry_delay(job.attempts))


def _usage_row(case_id: UUID, outcome: DraftOutcome) -> NewAiUsage:
    tokens = TokenCounts(
        uncached_input=outcome.uncached_input_tokens,
        cache_read=outcome.cache_read_tokens,
        cache_write=outcome.cache_write_tokens,
        output=outcome.output_tokens,
    )
    return anthropic_usage(case_id, AiStep.EVAL_DRAFTING, outcome.model, tokens, outcome.latency_ms)
