from uuid import UUID

from fastmcp import Context, FastMCP
from fastmcp.exceptions import ResourceError

from blossom.mcp.auth import app_container, staff_actor

ACTIVE_RULES_URI = "blossom://rules/active"
POLICY_DOCUMENT_URI = "blossom://policies/{document_id}"


async def active_rules(ctx: Context) -> str:
    """The refund rule values that every decision uses now, with their version."""
    await staff_actor(ctx)
    rule_sets = await app_container(ctx).policies.rule_sets()
    return rule_sets.active.model_dump_json(indent=2)


async def policy_document(document_id: str, ctx: Context) -> str:
    """One published policy document as markdown, section by section."""
    await staff_actor(ctx)
    sections = await app_container(ctx).policies.published_sections(UUID(document_id))
    if not sections:
        raise ResourceError("We could not find this document.")
    title = sections[0].document_title
    body = "\n\n".join(f"## {section.heading}\n{section.content}" for section in sections)
    return f"# {title}\n\n{body}"


def register_resources(mcp: FastMCP) -> None:
    mcp.resource(ACTIVE_RULES_URI, mime_type="application/json")(active_rules)
    mcp.resource(POLICY_DOCUMENT_URI, mime_type="text/markdown")(policy_document)
