from typing import Any

from langchain_core.messages import AIMessage, ToolMessage

from blossom.contracts.runs import NewRunEvent, RunEventType
from blossom.core.redaction import redact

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


def _model_events(message: AIMessage, latency_ms: int) -> list[NewRunEvent]:
    usage = message.usage_metadata
    input_tokens = usage["input_tokens"] if usage else 0
    output_tokens = usage["output_tokens"] if usage else 0
    cache_details = (usage.get("input_token_details") if usage else None) or {}
    events = [
        NewRunEvent(
            type=RunEventType.MODEL_CALLED,
            title="Thought about the next step",
            payload={
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "cache_read_tokens": cache_details.get("cache_read", 0),
                "latency_ms": latency_ms,
            },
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
        payload={"tool": tool_name, "status": message.status},
    )


def to_events(chunk: dict[str, Any], latency_ms: int) -> list[NewRunEvent]:
    if chunk.get("type") != "updates":
        return []
    events: list[NewRunEvent] = []
    for node_name, update in (chunk.get("data") or {}).items():
        if not isinstance(update, dict):
            continue
        for message in update.get("messages") or []:
            if node_name == "model" and isinstance(message, AIMessage):
                events.extend(_model_events(message, latency_ms))
            elif node_name == "tools" and isinstance(message, ToolMessage):
                tool_event = _tool_event(message)
                if tool_event:
                    events.append(tool_event)
    return events
