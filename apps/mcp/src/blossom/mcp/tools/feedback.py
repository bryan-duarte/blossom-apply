from collections.abc import Sequence
from uuid import UUID

from fastmcp import Context, FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.server.middleware import CallNext, Middleware, MiddlewareContext
from fastmcp.tools import Tool

from blossom.core.actor import Actor, ActorRole
from blossom.mcp.auth import app_container, staff_actor
from blossom.mcp.errors import domain_errors
from blossom.mcp.schemas import CandidateList
from blossom.mcp.tools.cases import READ_ONLY
from blossom.modules.eval_feedback.contract import CandidateView, Verdict
from mcp import types as mcp_types
from mcp.types import ToolAnnotations

SUPERVISOR_TAG = "supervisor"
REVIEW = ToolAnnotations(destructiveHint=True, idempotentHint=True, openWorldHint=False)


async def supervisor(ctx: Context) -> Actor:
    actor = await staff_actor(ctx)
    if actor.role is not ActorRole.SUPERVISOR:
        raise ToolError("Only an admin can review eval candidates.")
    return actor


async def list_eval_candidates(ctx: Context) -> CandidateList:
    """The eval candidates that wait for a review: each staff correction, with the expected
    result that the drafting model wrote. Accept the good ones to add them to the eval set."""
    await supervisor(ctx)
    return CandidateList(items=await app_container(ctx).eval_feedback.pending())


async def resolve_eval_candidate(
    ctx: Context, candidate_id: UUID, verdict: Verdict
) -> CandidateView:
    """Accept or discard one eval candidate. An accepted one goes into the eval set at the next
    export."""
    actor = await supervisor(ctx)
    with domain_errors():
        return await app_container(ctx).eval_feedback.resolve(actor, candidate_id, verdict)


class SupervisorToolsOnly(Middleware):
    """Hides the admin tools from other staff. The tools check the role again on each call."""

    async def on_list_tools(
        self,
        context: MiddlewareContext[mcp_types.ListToolsRequest],
        call_next: CallNext[mcp_types.ListToolsRequest, Sequence[Tool]],
    ) -> Sequence[Tool]:
        tools = await call_next(context)
        if await self._is_supervisor(context.fastmcp_context):
            return tools
        return [tool for tool in tools if SUPERVISOR_TAG not in tool.tags]

    async def _is_supervisor(self, ctx: Context | None) -> bool:
        if ctx is None:
            return False
        try:
            actor = await staff_actor(ctx)
        except ToolError:
            return False
        return actor.role is ActorRole.SUPERVISOR


def register_feedback_tools(mcp: FastMCP) -> None:
    mcp.add_middleware(SupervisorToolsOnly())
    mcp.tool(annotations=READ_ONLY, tags={SUPERVISOR_TAG})(list_eval_candidates)
    mcp.tool(annotations=REVIEW, tags={SUPERVISOR_TAG, "write"})(resolve_eval_candidate)
