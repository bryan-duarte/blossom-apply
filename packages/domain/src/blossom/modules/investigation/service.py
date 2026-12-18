import asyncio
from datetime import date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from blossom.core.db.engines import UnitOfWork
from blossom.core.errors import Conflict
from blossom.core.logging import get_logger
from blossom.core.messages import message_for
from blossom.core.redaction import redact
from blossom.modules.ai_usage.client import AiUsageClient, guardrail_usage
from blossom.modules.ai_usage.contract import AiStep
from blossom.modules.cases.client import CasesClient
from blossom.modules.cases.contract import FOLLOW_UP_STATUSES, CaseStatus
from blossom.modules.guardrails.client import GuardrailsClient
from blossom.modules.investigation.contract import (
    AgentExchange,
    PipelineProgress,
    RunAccepted,
    RunKind,
    RunRecord,
    RunStatus,
)
from blossom.modules.investigation.errors import (
    CaseCannotRun,
    QuestionBlocked,
    RunAlreadyActive,
)
from blossom.modules.investigation.progress import pipeline_progress
from blossom.modules.investigation.runner import AgentRunner
from blossom.modules.investigation.runs import RunsRepository
from blossom.modules.run_events.client import RunEventsClient
from blossom.modules.run_events.contract import NewRunEvent, RunEventType
from blossom.prompts.investigation.follow_up_question_prompt import FollowUpQuestionPrompt
from blossom.prompts.investigation.investigation_request_prompt import (
    InvestigationRequestPrompt,
)

RUN_INTERRUPTED = "run_interrupted"
INTERRUPTED_TITLE = "The assistant stopped before it finished"
# "Today" for the agent is the date at the credit union, not the date of the server.
CREDIT_UNION_TIME_ZONE = ZoneInfo("America/New_York")

logger = get_logger(__name__)


def _credit_union_today() -> date:
    return datetime.now(CREDIT_UNION_TIME_ZONE).date()


class InvestigationService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        runs: RunsRepository,
        cases: CasesClient,
        runner: AgentRunner,
        events: RunEventsClient,
        guardrails: GuardrailsClient,
        usage: AiUsageClient,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._runs = runs
        self._cases = cases
        self._runner = runner
        self._events = events
        self._guardrails = guardrails
        self._usage = usage
        self._active_tasks: set[asyncio.Task[None]] = set()

    async def start_run(self, case_id: UUID, actor_id: str) -> RunAccepted:
        run = await self._open_run(case_id, RunKind.INVESTIGATION, actor_id, question=None)
        case = await self._cases.find(case_id)
        prompt = InvestigationRequestPrompt(
            today=_credit_union_today(), member_language=case.language if case else None
        )
        self._launch(run, prompt.prompt_str)
        return RunAccepted(run_id=run.id, status=run.status)

    async def send_message(self, case_id: UUID, question: str, actor_id: str) -> RunAccepted:
        safe_question = await self._masked_question(case_id, question)
        # The team member sees the question as they wrote it; only the model gets the mask.
        run = await self._open_run(case_id, RunKind.FOLLOW_UP, actor_id, question=question)
        prompt = FollowUpQuestionPrompt(today=_credit_union_today(), question=safe_question)
        self._launch(run, prompt.prompt_str)
        return RunAccepted(run_id=run.id, status=run.status)

    async def _masked_question(self, case_id: UUID, question: str) -> str:
        verdict = await self._guardrails.check_input(question)
        if verdict.status == "checked":
            await self._usage.record(guardrail_usage(case_id, AiStep.QUESTION_CHECK, verdict))
        if verdict.status != "checked" or verdict.masked_text is None:
            logger.warning("question_check_unavailable")
            return redact(question)
        if verdict.injection_detected:
            raise QuestionBlocked()
        return verdict.masked_text

    async def exchanges(self, case_id: UUID) -> list[AgentExchange]:
        exchanges: list[AgentExchange] = []
        for run in await self._runs.follow_ups(case_id):
            answers = [
                str(event.payload.get("text", ""))
                for event in await self._events.history(run.id)
                if event.type is RunEventType.AGENT_MESSAGE
            ]
            exchanges.append(
                AgentExchange(
                    run_id=run.id,
                    question=run.question or "",
                    answer=answers[-1] if answers else None,
                    status=run.status,
                    asked_at=run.created_at,
                )
            )
        return exchanges

    async def pipeline_progress(self, conversation_id: int) -> PipelineProgress:
        case = await self._cases.find_by_conversation(conversation_id)
        if case is None:
            return pipeline_progress(None, [])
        run = await self._runs.latest_for_case(case.id, RunKind.INVESTIGATION)
        events = await self._events.history(run.id) if run else []
        return pipeline_progress(case.status, events)

    def _launch(self, run: RunRecord, prompt: str) -> None:
        task = asyncio.create_task(self._runner.run(run, prompt))
        self._active_tasks.add(task)
        task.add_done_callback(self._active_tasks.discard)

    async def reap_stale_runs(self) -> None:
        for run in await self._runs.fail_expired(RUN_INTERRUPTED):
            logger.warning("run_interrupted", extra={"run_id": str(run.id)})
            await self._events.append(
                run.id,
                NewRunEvent(
                    type=RunEventType.RUN_FINISHED,
                    title=INTERRUPTED_TITLE,
                    payload={"status": RunStatus.FAILED, "reason": message_for(RUN_INTERRUPTED)},
                ),
            )
            if run.kind is RunKind.FOLLOW_UP:
                continue
            try:
                async with self._unit_of_work.transaction() as session:
                    await self._cases.move(
                        session, run.case_id, CaseStatus.MANUAL_REVIEW, RUN_INTERRUPTED
                    )
            except Conflict:
                logger.warning("case_not_moved_after_interrupt", extra={"run_id": str(run.id)})

    async def _open_run(
        self, case_id: UUID, kind: RunKind, actor_id: str, question: str | None
    ) -> RunRecord:
        async with self._unit_of_work.transaction() as session:
            if kind is RunKind.FOLLOW_UP:
                case = await self._cases.lock(session, case_id)
                if case is None or case.status not in FOLLOW_UP_STATUSES:
                    raise CaseCannotRun()
            run = await self._runs.create(session, case_id, kind, actor_id, question)
            if run is None:
                raise RunAlreadyActive(await self._runs.active_run_id(case_id))
            if kind is RunKind.INVESTIGATION:
                await self._cases.move(session, case_id, CaseStatus.INVESTIGATING)
        logger.info("run_queued", extra={"run_id": str(run.id), "kind": kind})
        return run
