import asyncio
import time
from typing import Any

from anthropic import APIError
from langchain.agents.middleware.model_call_limit import ModelCallLimitExceededError
from langchain.agents.middleware.tool_call_limit import ToolCallLimitExceededError

from blossom.clients.cases import CasesClient
from blossom.clients.run_events import RunEventsClient
from blossom.contracts.cases import CaseStatus
from blossom.contracts.runs import (
    NewRunEvent,
    RunEventType,
    RunKind,
    RunOutcome,
    RunRecord,
    RunStatus,
)
from blossom.core.db.engines import UnitOfWork
from blossom.core.errors import Conflict
from blossom.core.logging import get_logger
from blossom.core.messages import message_for
from blossom.core.observability import bind_run
from blossom.modules.investigation.events import to_events
from blossom.modules.investigation.outcomes import RunOutcomes
from blossom.modules.investigation.resilience import is_busy
from blossom.modules.investigation.runs import RunsRepository

MILLISECONDS = 1000
FINISHED_TITLES = {
    RunStatus.SUCCEEDED: "Request ready for your decision",
    RunStatus.HANDED_OFF: "Needs a person",
    RunStatus.FAILED: "The assistant could not finish",
}
ANSWERED_TITLE = "Answered your question"

logger = get_logger(__name__)


def failed(reason_code: str) -> RunOutcome:
    return RunOutcome(status=RunStatus.FAILED, reason_code=reason_code)


def reason_for(exc: Exception) -> str:
    if isinstance(exc, ModelCallLimitExceededError | ToolCallLimitExceededError):
        return "run_limit_reached"
    if is_busy(exc):
        return "assistant_busy"
    if isinstance(exc, APIError):
        return "assistant_unavailable"
    return "run_failed"


class AgentRunner:
    def __init__(
        self,
        agent: Any,
        runs: RunsRepository,
        events: RunEventsClient,
        cases: CasesClient,
        unit_of_work: UnitOfWork,
        outcomes: RunOutcomes,
        run_timeout_s: float,
    ) -> None:
        self._agent = agent
        self._runs = runs
        self._events = events
        self._cases = cases
        self._unit_of_work = unit_of_work
        self._outcomes = outcomes
        self._run_timeout_s = run_timeout_s

    async def run(self, run: RunRecord, prompt: str) -> None:
        bind_run(run.id, run.case_id)
        await self._runs.mark_running(run.id)
        await self._events.append(
            run.id, NewRunEvent(type=RunEventType.RUN_STARTED, title="Started working on the case")
        )
        heartbeat = asyncio.create_task(self._runs.keep_alive(run.id))
        try:
            outcome = await self._outcome_of_agent(run, prompt)
        finally:
            heartbeat.cancel()
            self._outcomes.take(run.id)
        if not await self._finish(run, outcome):
            return
        await self._events.append(run.id, self._finished_event(run, outcome))

    async def _outcome_of_agent(self, run: RunRecord, prompt: str) -> RunOutcome:
        if self._agent is None:
            return failed("assistant_unavailable")
        try:
            async with asyncio.timeout(self._run_timeout_s):
                await self._stream(run, prompt)
        except TimeoutError:
            return self._outcomes.take(run.id) or failed("run_timed_out")
        except Exception as exc:
            logger.exception("run_failed", extra={"run_id": str(run.id)})
            return self._outcomes.take(run.id) or failed(reason_for(exc))
        recorded = self._outcomes.take(run.id)
        if recorded is not None:
            return recorded
        if run.kind is RunKind.FOLLOW_UP:
            return RunOutcome(status=RunStatus.SUCCEEDED)
        return failed("run_ended_without_outcome")

    async def _stream(self, run: RunRecord, prompt: str) -> None:
        config = {
            "configurable": {
                "thread_id": str(run.case_id),
                "case_id": str(run.case_id),
                "run_id": str(run.id),
            }
        }
        previous_chunk_at = time.monotonic()
        async for chunk in self._agent.astream(
            {"messages": [{"role": "user", "content": prompt}]},
            config,
            stream_mode=["updates", "custom"],
            subgraphs=True,
            version="v2",
        ):
            now = time.monotonic()
            latency_ms = int((now - previous_chunk_at) * MILLISECONDS)
            previous_chunk_at = now
            for event in to_events(chunk, latency_ms):
                await self._events.append(run.id, event)

    def _finished_event(self, run: RunRecord, outcome: RunOutcome) -> NewRunEvent:
        is_plain_answer = run.kind is RunKind.FOLLOW_UP and outcome.refund_request_id is None
        title = (
            ANSWERED_TITLE
            if is_plain_answer and outcome.status is RunStatus.SUCCEEDED
            else FINISHED_TITLES[outcome.status]
        )
        return NewRunEvent(
            type=RunEventType.RUN_FINISHED,
            title=title,
            payload={
                "status": outcome.status,
                "reason": message_for(outcome.reason_code) if outcome.reason_code else None,
            },
        )

    async def _finish(self, run: RunRecord, outcome: RunOutcome) -> bool:
        try:
            async with self._unit_of_work.transaction() as session:
                finished = await self._runs.finish(
                    session, run.id, outcome.status, outcome.reason_code
                )
                for target in _case_targets(run, outcome) if finished else []:
                    await self._cases.move(session, run.case_id, target, outcome.reason_code)
        except Conflict:
            logger.warning("case_not_moved_after_run", extra={"run_id": str(run.id)})
            async with self._unit_of_work.transaction() as session:
                return await self._runs.finish(session, run.id, outcome.status, outcome.reason_code)
        return finished


def _case_targets(run: RunRecord, outcome: RunOutcome) -> list[CaseStatus]:
    is_follow_up = run.kind is RunKind.FOLLOW_UP
    if outcome.refund_request_id is not None and is_follow_up:
        return [CaseStatus.INVESTIGATING, CaseStatus.AWAITING_DECISION]
    if outcome.refund_request_id is not None:
        return [CaseStatus.AWAITING_DECISION]
    if is_follow_up:
        return []
    return [CaseStatus.MANUAL_REVIEW]
