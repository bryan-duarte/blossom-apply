from typing import Any, Final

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
from langchain_anthropic.middleware import AnthropicPromptCachingMiddleware
from langgraph.checkpoint.base import BaseCheckpointSaver

from blossom.core.settings import AgentSettings
from blossom.modules.investigation.resilience import model_layers, tool_layers
from blossom.modules.investigation.timing import CallTimingMiddleware
from blossom.modules.investigation.tools import InvestigationTools
from blossom.prompts.investigation.policy_researcher_prompt import PolicyResearcherPrompt
from blossom.prompts.investigation.refund_investigator_prompt import RefundInvestigatorPrompt

FILESYSTEM_TOOLS = frozenset(
    {"ls", "read_file", "write_file", "edit_file", "delete", "glob", "grep", "execute"}
)
TOOL_CALLS_PER_RUN = 25
MODEL_CALLS_PER_RUN = 15
POLICY_RESEARCHER = "policy-researcher"
# The system prompt and the tools are the same on every call of a run, so the API reads
# them from its cache after the first call.
PROMPT_CACHE_TTL: Final = "5m"


def build_agent(
    settings: AgentSettings, tools: InvestigationTools, checkpointer: BaseCheckpointSaver[Any]
) -> Any:
    if settings.api_key is None:
        return None
    model = _chat_model(settings, settings.model)
    fallback = _chat_model(settings, settings.fallback_model) if settings.fallback_model else None
    limits: list[AgentMiddleware[Any, Any, Any]] = [
        TodoListMiddleware(),
        ToolCallLimitMiddleware(run_limit=TOOL_CALLS_PER_RUN, exit_behavior="error"),
        ModelCallLimitMiddleware(run_limit=MODEL_CALLS_PER_RUN, exit_behavior="error"),
    ]
    return create_deep_agent(
        model=model,
        system_prompt=RefundInvestigatorPrompt().prompt_str,
        tools=tools.main_tools(),
        subagents=[
            {
                "name": POLICY_RESEARCHER,
                "description": PolicyResearcherPrompt.task_description,
                "system_prompt": PolicyResearcherPrompt().prompt_str,
                "tools": tools.policy_tools(),
                "middleware": [
                    *model_layers(settings, fallback),
                    *tool_layers(),
                    CallTimingMiddleware(),
                    AnthropicPromptCachingMiddleware(ttl=PROMPT_CACHE_TTL),
                ],
            }
        ],
        middleware=[
            *model_layers(settings, fallback),
            *tool_layers(),
            CallTimingMiddleware(),
            AnthropicPromptCachingMiddleware(ttl=PROMPT_CACHE_TTL),
            *limits,
        ],
        checkpointer=checkpointer,
        name="refund-investigator",
    )


def _chat_model(settings: AgentSettings, model_name: str) -> ChatAnthropic:
    register_harness_profile(
        f"anthropic:{model_name}",
        HarnessProfile(
            excluded_tools=FILESYSTEM_TOOLS,
            general_purpose_subagent=GeneralPurposeSubagentProfile(enabled=False),
        ),
    )
    return ChatAnthropic(
        model=model_name,
        api_key=settings.api_key,
        timeout=settings.call_timeout_s,
        max_retries=settings.max_retries,
    )
