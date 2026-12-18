import time
from collections.abc import Awaitable, Callable
from typing import Any

from langchain.agents.middleware import AgentMiddleware
from langchain.agents.middleware.types import ModelRequest, ModelResponse, ToolCallRequest
from langchain_core.messages import AIMessage, BaseMessage, ToolMessage
from langgraph.types import Command

from blossom.core.observability import elapsed_ms

LATENCY_KEY = "latency_ms"


def _stamp_latency(messages: list[Any], latency_ms: int) -> None:
    for message in messages:
        if isinstance(message, BaseMessage):
            message.response_metadata[LATENCY_KEY] = latency_ms


def _tool_messages(outcome: ToolMessage | Command[Any]) -> list[Any]:
    if isinstance(outcome, ToolMessage):
        return [outcome]
    update = outcome.update if isinstance(outcome.update, dict) else {}
    return [message for message in update.get("messages", []) if isinstance(message, ToolMessage)]


class CallTimingMiddleware(AgentMiddleware[Any, Any, Any]):
    """Times one attempt of each model and tool call. It sits inside the retry layers."""

    async def awrap_model_call(
        self,
        request: ModelRequest[Any],
        handler: Callable[[ModelRequest[Any]], Awaitable[ModelResponse[Any]]],
    ) -> ModelResponse[Any]:
        started_at = time.monotonic()
        response = await handler(request)
        answers = [message for message in response.result if isinstance(message, AIMessage)]
        _stamp_latency(answers, elapsed_ms(started_at))
        return response

    async def awrap_tool_call(
        self,
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], Awaitable[ToolMessage | Command[Any]]],
    ) -> ToolMessage | Command[Any]:
        started_at = time.monotonic()
        outcome = await handler(request)
        _stamp_latency(_tool_messages(outcome), elapsed_ms(started_at))
        return outcome
