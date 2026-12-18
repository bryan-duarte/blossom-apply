import asyncio
from typing import Any

import langsmith
from anthropic import APIError
from langchain.agents.middleware.model_call_limit import ModelCallLimitExceededError
from langchain.agents.middleware.tool_call_limit import ToolCallLimitExceededError

from blossom.core.db.engines import UnitOfWork
from blossom.core.errors import Conflict
from blossom.core.logging import get_logger
from blossom.core.messages import message_for
from blossom.core.observability import bind_run, emit_metric
from blossom.modules.ai_usage.client import AiUsageClient
from blossom.modules.ai_usage.contract import AiProvider, CostSource, NewAiUsage
from blossom.modules.cases.client import CasesClient
from blossom.modules.cases.contract import CaseStatus
from blossom.modules.investigation.contract import RunKind, RunOutcome, RunRecord, RunStatus
from blossom.modules.investigation.events import to_events
from blossom.modules.investigation.facts_cache import RunFactsCache
from blossom.modules.investigation.outcomes import RunOutcomes
from blossom.modules.investigation.resilience import is_busy
from blossom.modules.investigation.runs import RunsRepository
from blossom.modules.investigation.schemas import ModelCallPayload, ToolCallPayload
from blossom.modules.run_events.client import RunEventsClient
from blossom.modules.run_events.contract import NewRunEvent, RunEventType

MICRO_DOLLARS_PER_DOLLAR = 1_000_000
FINISHED_TITLES = {
    RunStatus.SUCCEEDED: "Request ready for your decision",
    RunStatus.HANDED_OFF: "Needs a person",
    RunStatus.FAILED: "The assistant could not finish",
}
ANSWERED_TITLE = "Answered your question"
TRACE_NAMES = {RunKind.INVESTIGATION: "investigation-run", RunKind.FOLLOW_UP: "follow-up-run"}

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
        facts_cache: RunFactsCache,
        run_timeout_s: float,
        usage: AiUsageClient,
        primary_model: str,
    ) -> None:
        self._agent = agent
        self._runs = runs
        self._events = events
        self._cases = cases
        self._unit_of_work = unit_of_work
        self._outcomes = outcomes
        self._facts_cache = facts_cache
        self._run_timeout_s = run_timeout_s
        self._usage = usage
        self._primary_model = primary_model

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
            self._facts_cache.forget(run.id)
        finished = await self._finish(run, outcome)
        _emit_run_outcome(run, outcome)
        if not finished:
            return
        await self._events.append(run.id, self._finished_event(run, outcome))

    async def _outcome_of_agent(self, run: RunRecord, prompt: str) -> RunOutcome:
        """One LangSmith trace per run: the agent graph, its model calls and its tools nest
        under it, and the thread id groups the runs of a case into one LangSmith thread."""
        with langsmith.trace(
            TRACE_NAMES[run.kind],
            run_type="chain",
            # The prompt holds the masked question; run.question is the unmasked original.
            inputs={"prompt": prompt},
            tags=[run.kind.value],
            metadata={
                "thread_id": str(run.thread_id),
                "case_id": str(run.case_id),
                "run_id": str(run.id),
                "run_kind": run.kind.value,
                "actor_id": run.actor_id,
                "primary_model": self._primary_model,
            },
        ) as trace:
            outcome = await self._agent_outcome(run, prompt)
            trace.end(outputs=outcome.model_dump(mode="json"))
        return outcome

    async def _agent_outcome(self, run: RunRecord, prompt: str) -> RunOutcome:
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
                "thread_id": str(run.thread_id),
                "case_id": str(run.case_id),
                "run_id": str(run.id),
            }
        }
        async for chunk in self._agent.astream(
            {"messages": [{"role": "user", "content": prompt}]},
            config,
            stream_mode=["updates", "custom"],
            subgraphs=True,
            version="v2",
        ):
            for event in to_events(chunk, self._primary_model):
                await self._events.append(run.id, event)
                await self._record_usage(run, event)

    async def _record_usage(self, run: RunRecord, event: NewRunEvent) -> None:
        if event.type is RunEventType.MODEL_CALLED:
            model_call = ModelCallPayload.model_validate(event.payload)
            await self._usage.record(_ledger_row(run, model_call))
            _emit_model_call(model_call)
        elif event.type is RunEventType.TOOL_FINISHED:
            _emit_tool_call(ToolCallPayload.model_validate(event.payload))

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
                "note": outcome.note,
            },
        )

    async def _finish(self, run: RunRecord, outcome: RunOutcome) -> bool:
        try:
            async with self._unit_of_work.transaction() as session:
                finished = await self._runs.finish(session, run.id, outcome)
                for target in _case_targets(run, outcome) if finished else []:
                    await self._cases.move(session, run.case_id, target, outcome.reason_code)
        except Conflict:
            logger.warning("case_not_moved_after_run", extra={"run_id": str(run.id)})
            async with self._unit_of_work.transaction() as session:
                return await self._runs.finish(session, run.id, outcome)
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


def _ledger_row(run: RunRecord, model_call: ModelCallPayload) -> NewAiUsage:
    return NewAiUsage(
        case_id=run.case_id,
        run_id=run.id,
        step=model_call.step,
        provider=AiProvider.ANTHROPIC,
        model=model_call.model,
        input_tokens=model_call.uncached_input_tokens,
        output_tokens=model_call.output_tokens,
        cache_read_tokens=model_call.cache_read_tokens,
        cache_write_tokens=model_call.cache_write_tokens,
        latency_ms=model_call.latency_ms,
        cost_usd=model_call.cost_usd,
        cost_source=CostSource.UNKNOWN if model_call.cost_usd is None else CostSource.PRICE_TABLE,
        fallback_used=model_call.fallback_used,
    )


def _emit_model_call(model_call: ModelCallPayload) -> None:
    cost_micro_usd = int((model_call.cost_usd or 0) * MICRO_DOLLARS_PER_DOLLAR)
    emit_metric(
        "model_call",
        {"model": model_call.model, "step": model_call.step},
        {
            "latency_ms": (model_call.latency_ms, "Milliseconds"),
            "input_tokens": (model_call.uncached_input_tokens, "Count"),
            "output_tokens": (model_call.output_tokens, "Count"),
            "cache_read_tokens": (model_call.cache_read_tokens, "Count"),
            "cache_write_tokens": (model_call.cache_write_tokens, "Count"),
            "cost_micro_usd": (cost_micro_usd, "None"),
            "fallback_calls": (int(model_call.fallback_used), "Count"),
        },
    )


def _emit_tool_call(tool_call: ToolCallPayload) -> None:
    emit_metric(
        "tool_call",
        {"tool": tool_call.tool, "status": tool_call.status},
        {"latency_ms": (tool_call.latency_ms, "Milliseconds"), "calls": (1, "Count")},
    )


def _emit_run_outcome(run: RunRecord, outcome: RunOutcome) -> None:
    emit_metric(
        "run_outcome",
        {
            "kind": run.kind,
            "status": outcome.status,
            "reason": outcome.reason_code or "none",
        },
        {"runs": (1, "Count")},
    )
