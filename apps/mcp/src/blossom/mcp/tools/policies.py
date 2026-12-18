from typing import Annotated

from fastmcp import Context, FastMCP
from pydantic import Field

from blossom.mcp.auth import app_container, staff_actor
from blossom.mcp.schemas import PolicySearchResult
from blossom.mcp.tools.cases import READ_ONLY

MAX_POLICY_RESULTS = 8


async def search_policies(
    ctx: Context,
    query: Annotated[str, Field(min_length=2, max_length=300)],
    top: Annotated[int, Field(ge=1, le=MAX_POLICY_RESULTS)] = 5,
) -> PolicySearchResult:
    """Search the policy documents of the credit union. Each hit has its document title, its
    heading and the exact text, so you can quote it."""
    await staff_actor(ctx)
    hits = await app_container(ctx).policies.search(query, top)
    return PolicySearchResult(items=hits)


def register_policy_tools(mcp: FastMCP) -> None:
    mcp.tool(annotations=READ_ONLY, tags={"read"})(search_policies)
