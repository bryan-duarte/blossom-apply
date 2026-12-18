from fastmcp import FastMCP

from blossom.mcp.schemas import QueueView


def review_next_case(view: QueueView = "decide") -> str:
    """Guide the agent through one case review: find, read, check, then decide or ask."""
    return f"""Review the next refund case for me.

1. Call find_cases with view="{view}" and limit=5. Take the case that waited the longest.
2. Call get_case with detail="full". Read the member message, the fee day timeline and the
   standing of the member.
3. Check the rule results and the citations. Every rule must pass for a refund, and each quote
   must support the reply. Read blossom://rules/active when a limit matters.
4. If something is unclear, call ask_agent with one short question, or rerun_investigation when
   the draft is wrong.
5. Tell me what you recommend and why, in two or three sentences. Then call decide_case. It asks
   me to confirm before anything is saved. Never call it twice for the same case.
"""


def register_prompts(mcp: FastMCP) -> None:
    mcp.prompt(tags={"workflow"})(review_next_case)
