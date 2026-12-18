import asyncio
from typing import Annotated
from uuid import UUID

from fastmcp import Context, FastMCP
from pydantic import Field

from blossom.container import Container
from blossom.core.settings import get_settings
from blossom.mcp.auth import app_container, staff_actor
from blossom.mcp.errors import domain_errors
from blossom.mcp.schemas import AgentRunResult
from blossom.modules.investigation.contract import QUESTION_MAX_CHARS
from blossom.modules.run_events.contract import RunEventType
from mcp.types import ToolAnnotations

TASK_TIMEOUT_MARGIN_S = 30
PROGRESS_EVENTS = frozenset({RunEventType.STEP, RunEventType.TOOL_CALLED})
AGENT_WORK = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=True)
STILL_RUNNING = "The agent is still working. Call get_case later to see the result."


async def follow_run(ctx: Context, container: Container, run_id: UUID) -> bool:
    """Reports each step as progress. False when the run did not finish in time."""
    timeout_s = get_settings().agent.run_timeout_s + TASK_TIMEOUT_MARGIN_S
    steps = 0
    try:
        async with asyncio.timeout(timeout_s):
            async for event in container.run_events.follow(run_id, 0):
                if event.type in PROGRESS_EVENTS:
                    steps += 1
                    await ctx.report_progress(steps, message=event.title)
                if event.type is RunEventType.RUN_FINISHED:
                    return True
    except TimeoutError:
        return False
    return False


async def rerun_investigation(ctx: Context, case_id: UUID) -> AgentRunResult:
    """Ask the agent to investigate the case again and draft a new request. It takes a minute
    or two; progress shows each step. Returns the new status and the draft."""
    actor = await staff_actor(ctx)
    container = app_container(ctx)
    with domain_errors():
        accepted = await container.investigation.start_run(case_id, actor.id)
    finished = await follow_run(ctx, container, accepted.run_id)
    if not finished:
        return AgentRunResult(run_id=accepted.run_id, finished=False, message=STILL_RUNNING)
    case = await container.cases.detail(case_id)
    request = case.refund_request
    return AgentRunResult(
        run_id=accepted.run_id,
        finished=True,
        case_status=case.status,
        recommendation=request.recommendation if request else None,
        summary=request.summary if request else case.attention_reason,
        draft_reply=request.draft_reply if request else None,
        message="The agent finished. Call get_case for the full evidence.",
    )


async def ask_agent(
    ctx: Context,
    case_id: UUID,
    question: Annotated[str, Field(min_length=1, max_length=QUESTION_MAX_CHARS)],
) -> AgentRunResult:
    """Ask the investigation agent a follow-up question about the case, for example about a
    policy. It does not change the request. Returns the answer of the agent."""
    actor = await staff_actor(ctx)
    container = app_container(ctx)
    with domain_errors():
        accepted = await container.investigation.send_message(case_id, question, actor.id)
    finished = await follow_run(ctx, container, accepted.run_id)
    if not finished:
        return AgentRunResult(run_id=accepted.run_id, finished=False, message=STILL_RUNNING)
    exchanges = await container.investigation.exchanges(case_id)
    answer = next(
        (exchange.answer for exchange in exchanges if exchange.run_id == accepted.run_id), None
    )
    return AgentRunResult(
        run_id=accepted.run_id,
        finished=True,
        answer=answer,
        message="The agent answered." if answer else "The agent did not answer this time.",
    )


def register_run_tools(mcp: FastMCP) -> None:
    mcp.tool(annotations=AGENT_WORK, tags={"agent"}, task=True)(rerun_investigation)
    mcp.tool(annotations=AGENT_WORK, tags={"agent"}, task=True)(ask_agent)
