from typing import Any

from deepagents import create_deep_agent
from deepagents.profiles import (
    GeneralPurposeSubagentProfile,
    HarnessProfile,
    register_harness_profile,
)
from langchain.agents.middleware import (
    AgentMiddleware,
    ModelCallLimitMiddleware,
    TodoListMiddleware,
    ToolCallLimitMiddleware,
)
from langchain_anthropic import ChatAnthropic
from langgraph.checkpoint.base import BaseCheckpointSaver

from blossom.core.settings import AgentSettings
from blossom.modules.investigation.prompts import MAIN_PROMPT, POLICY_RESEARCHER_PROMPT
from blossom.modules.investigation.tools import InvestigationTools

FILESYSTEM_TOOLS = frozenset(
    {"ls", "read_file", "write_file", "edit_file", "delete", "glob", "grep", "execute"}
)
TOOL_CALLS_PER_RUN = 25
MODEL_CALLS_PER_RUN = 15
POLICY_RESEARCHER = "policy-researcher"


def build_agent(
    settings: AgentSettings, tools: InvestigationTools, checkpointer: BaseCheckpointSaver[Any]
) -> Any:
    if settings.api_key is None:
        return None
    register_harness_profile(
        f"anthropic:{settings.model}",
        HarnessProfile(
            excluded_tools=FILESYSTEM_TOOLS,
            general_purpose_subagent=GeneralPurposeSubagentProfile(enabled=False),
        ),
    )
    model = ChatAnthropic(
        model=settings.model,
        api_key=settings.api_key,
        timeout=settings.call_timeout_s,
        max_retries=settings.max_retries,
        temperature=0,
    )
    limits: list[AgentMiddleware[Any, Any, Any]] = [
        TodoListMiddleware(),
        ToolCallLimitMiddleware(run_limit=TOOL_CALLS_PER_RUN, exit_behavior="error"),
        ModelCallLimitMiddleware(run_limit=MODEL_CALLS_PER_RUN, exit_behavior="error"),
    ]
    return create_deep_agent(
        model=model,
        system_prompt=MAIN_PROMPT,
        tools=tools.main_tools(),
        subagents=[
            {
                "name": POLICY_RESEARCHER,
                "description": "Finds the credit union rule that applies and returns exact quotes.",
                "system_prompt": POLICY_RESEARCHER_PROMPT,
                "tools": tools.policy_tools(),
            }
        ],
        middleware=limits,
        checkpointer=checkpointer,
        name="refund-investigator",
    )
