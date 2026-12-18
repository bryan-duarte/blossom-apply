import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastmcp import FastMCP
from fastmcp_tasks import TasksExtension
from starlette.requests import Request
from starlette.responses import JSONResponse

from blossom.container import Container, build_container
from blossom.core.logging import configure_logging
from blossom.core.settings import McpSettings, get_settings
from blossom.mcp.auth import CONTAINER_KEY, staff_token_verifier
from blossom.mcp.prompts import register_prompts
from blossom.mcp.resources import register_resources
from blossom.mcp.tools.cases import register_case_tools
from blossom.mcp.tools.decisions import register_decision_tools
from blossom.mcp.tools.feedback import register_feedback_tools
from blossom.mcp.tools.policies import register_policy_tools
from blossom.mcp.tools.runs import register_run_tools
from mcp.server.request_state import RequestStateSecurity

SERVER_NAME = "blossom-analyst"
INSTRUCTIONS = (
    "Tools for a credit-union analyst who reviews fee refund drafts. "
    "Start with find_cases, read a case with get_case, then decide_case. "
    "decide_case is sensitive: it asks the person to confirm before money moves."
)


@asynccontextmanager
async def lifespan(server: FastMCP) -> AsyncIterator[dict[str, Container]]:
    settings = get_settings()
    configure_logging(settings.log_level)
    container = await build_container(settings)
    reaper = asyncio.create_task(container.reap_stale_runs_forever())
    try:
        yield {CONTAINER_KEY: container}
    finally:
        reaper.cancel()
        await container.close()


async def health(_: Request) -> JSONResponse:
    return JSONResponse({"status": "ok"})


def build_server(settings: McpSettings) -> FastMCP:
    mcp = FastMCP(
        SERVER_NAME,
        instructions=INSTRUCTIONS,
        lifespan=lifespan,
        auth=staff_token_verifier(settings),
        mask_error_details=True,
        request_state_security=RequestStateSecurity(
            keys=[settings.request_state_key.get_secret_value()], audience=SERVER_NAME
        ),
    )
    mcp.custom_route("/health", methods=["GET"])(health)
    mcp.add_extension(TasksExtension())
    register_case_tools(mcp)
    register_decision_tools(mcp)
    register_run_tools(mcp)
    register_policy_tools(mcp)
    register_feedback_tools(mcp)
    register_resources(mcp)
    register_prompts(mcp)
    return mcp
