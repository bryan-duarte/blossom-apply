from typing import Any

from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.messages.ai import UsageMetadata

from blossom.core.ai_catalog import model_info
from blossom.core.costs import TokenCounts, price_call
from blossom.core.redaction import redact
from blossom.modules.ai_usage.contract import AiStep
from blossom.modules.investigation.schemas import ModelCallPayload, ToolCallPayload
from blossom.modules.investigation.timing import LATENCY_KEY
from blossom.modules.run_events.contract import NewRunEvent, RunEventType

TOOL_TITLES: dict[str, tuple[str, str]] = {
    "get_case": ("Reading the member's message", "Read the member's message"),
    "list_fee_day_transactions": (
        "Checking the order of the payments",
        "Checked the order of the payments",
    ),
    "get_refund_history": ("Checking past refunds", "Checked past refunds"),
    "get_member_standing": ("Checking the member's standing", "Checked the member's standing"),
    "get_refund_rules": ("Reading the refund rules", "Read the refund rules"),
    "task": ("Looking for the policy that applies", "Found the policy that applies"),
    "search_policies": ("Searching the policy documents", "Searched the policy documents"),
    "create_refund_request": ("Preparing the request", "Prepared the request"),
    "hand_off_to_person": ("Handing the case to a person", "Handed the case to a person"),
}
DEFAULT_TITLES = ("Working on the case", "Finished a step")
PLANNING_TOOL = "write_todos"
CACHE_WRITE_KEYS = ("cache_creation", "ephemeral_5m_input_tokens", "ephemeral_1h_input_tokens")


def _token_counts(usage: UsageMetadata | None) -> TokenCounts:
    if usage is None:
        return TokenCounts(uncached_input=0, cache_read=0, cache_write=0, output=0)
    cache_details: dict[str, Any] = dict(usage.get("input_token_details") or {})
    cache_read = int(cache_details.get("cache_read") or 0)
    cache_write = sum(int(cache_details.get(key) or 0) for key in CACHE_WRITE_KEYS)
    return TokenCounts(
        uncached_input=usage["input_tokens"] - cache_read - cache_write,
        cache_read=cache_read,
        cache_write=cache_write,
        output=usage["output_tokens"],
    )


def _model_call_payload(message: AIMessage, step: AiStep, primary_model: str) -> ModelCallPayload:
    model = str(message.response_metadata.get("model_name") or primary_model)
    tokens = _token_counts(message.usage_metadata)
    primary = model_info(primary_model)
    answered_by = model_info(model)
    is_fallback = answered_by is not None and primary is not None and answered_by != primary
    return ModelCallPayload(
        model=model,
        step=step,
        input_tokens=tokens.prompt,
        uncached_input_tokens=tokens.uncached_input,
        output_tokens=tokens.output,
        cache_read_tokens=tokens.cache_read,
        cache_write_tokens=tokens.cache_write,
        latency_ms=int(message.response_metadata.get(LATENCY_KEY, 0)),
        cost_usd=price_call(model, tokens),
        fallback_used=is_fallback,
    )


def _model_events(message: AIMessage, step: AiStep, primary_model: str) -> list[NewRunEvent]:
    payload = _model_call_payload(message, step, primary_model)
    events = [
        NewRunEvent(
            type=RunEventType.MODEL_CALLED,
            title="Thought about the next step",
            payload=payload.model_dump(mode="json"),
        )
    ]
    for call in message.tool_calls:
        if call["name"] == PLANNING_TOOL:
            events.extend(_plan_events(call["args"]))
            continue
        calling_title, _ = TOOL_TITLES.get(call["name"], DEFAULT_TITLES)
        events.append(
            NewRunEvent(
                type=RunEventType.TOOL_CALLED, title=calling_title, payload={"tool": call["name"]}
            )
        )
    text = message.text.strip() if isinstance(message.text, str) else ""
    if text and not message.tool_calls:
        events.append(
            NewRunEvent(
                type=RunEventType.AGENT_MESSAGE, title="Assistant", payload={"text": redact(text)}
            )
        )
    return events


def _plan_events(arguments: dict[str, Any]) -> list[NewRunEvent]:
    todos = arguments.get("todos") or []
    return [
        NewRunEvent(
            type=RunEventType.STEP,
            title=str(todo.get("content", ""))[:200],
            payload={"status": todo.get("status")},
        )
        for todo in todos
        if isinstance(todo, dict) and todo.get("content")
    ]


def _tool_event(message: ToolMessage) -> NewRunEvent | None:
    tool_name = message.name or ""
    if tool_name == PLANNING_TOOL:
        return None
    _, finished_title = TOOL_TITLES.get(tool_name, DEFAULT_TITLES)
    return NewRunEvent(
        type=RunEventType.TOOL_FINISHED,
        title=finished_title,
        payload=ToolCallPayload(
            tool=tool_name,
            status=message.status,
            latency_ms=int(message.response_metadata.get(LATENCY_KEY, 0)),
        ).model_dump(mode="json"),
    )


def to_events(chunk: dict[str, Any], primary_model: str) -> list[NewRunEvent]:
    if chunk.get("type") != "updates":
        return []
    is_subagent_chunk = bool(chunk.get("ns"))
    step = AiStep.POLICY_RESEARCH if is_subagent_chunk else AiStep.INVESTIGATION
    events: list[NewRunEvent] = []
    for node_name, update in (chunk.get("data") or {}).items():
        if not isinstance(update, dict):
            continue
        for message in update.get("messages") or []:
            if node_name == "model" and isinstance(message, AIMessage):
                events.extend(_model_events(message, step, primary_model))
            elif node_name == "tools" and isinstance(message, ToolMessage):
                tool_event = _tool_event(message)
                if tool_event:
                    events.append(tool_event)
    return events
