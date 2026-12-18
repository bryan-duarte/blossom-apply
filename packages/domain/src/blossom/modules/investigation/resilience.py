from typing import Any

import httpx
from anthropic import APIConnectionError, APIStatusError
from langchain.agents.middleware import (
    AgentMiddleware,
    ModelFallbackMiddleware,
    ModelRetryMiddleware,
    ToolErrorMiddleware,
    ToolRetryMiddleware,
)
from langchain.agents.middleware.model_call_limit import ModelCallLimitExceededError
from langchain.agents.middleware.tool_call_limit import ToolCallLimitExceededError
from langchain.agents.middleware.types import ToolCallRequest
from langchain_core.language_models import BaseChatModel
from sqlalchemy.exc import OperationalError

from blossom.core.errors import TransientDependencyError
from blossom.core.logging import get_logger
from blossom.core.settings import AgentSettings
from blossom.modules.investigation.tools import TOOL_UNAVAILABLE

TRANSIENT_STATUS = frozenset({408, 429, 500, 502, 503, 504, 529})
BUSY_STATUS = frozenset({429, 529})
MODEL_RETRY_FIRST_DELAY_S = 1.0
MODEL_RETRY_MAX_DELAY_S = 8.0
TOOL_RETRIES = 2
TOOL_RETRY_FIRST_DELAY_S = 0.5
TOOL_RETRY_MAX_DELAY_S = 4.0
BACKOFF_FACTOR = 2.0
TRANSIENT_TOOL_ERRORS = (
    TimeoutError,
    ConnectionError,
    httpx.TransportError,
    OperationalError,
    TransientDependencyError,
)
RUN_LIMIT_ERRORS = (ToolCallLimitExceededError, ModelCallLimitExceededError)

Layers = list[AgentMiddleware[Any, Any, Any]]

logger = get_logger(__name__)


def is_transient(exc: Exception) -> bool:
    if isinstance(exc, APIConnectionError):
        return True
    return isinstance(exc, APIStatusError) and exc.status_code in TRANSIENT_STATUS


def is_busy(exc: Exception) -> bool:
    return isinstance(exc, APIStatusError) and exc.status_code in BUSY_STATUS


def model_layers(settings: AgentSettings, fallback: BaseChatModel | None) -> Layers:
    retry = ModelRetryMiddleware(
        max_retries=settings.retry_attempts,
        retry_on=is_transient,
        on_failure="error",
        initial_delay=MODEL_RETRY_FIRST_DELAY_S,
        backoff_factor=BACKOFF_FACTOR,
        max_delay=MODEL_RETRY_MAX_DELAY_S,
        jitter=True,
    )
    if fallback is None:
        return [retry]
    return [ModelFallbackMiddleware(fallback, fallback_on=is_transient), retry]


def tool_layers() -> Layers:
    return [
        ToolErrorMiddleware(on_error=_tool_unavailable),
        ToolRetryMiddleware(
            max_retries=TOOL_RETRIES,
            retry_on=TRANSIENT_TOOL_ERRORS,
            on_failure="error",
            initial_delay=TOOL_RETRY_FIRST_DELAY_S,
            backoff_factor=BACKOFF_FACTOR,
            max_delay=TOOL_RETRY_MAX_DELAY_S,
            jitter=True,
        ),
    ]


def _tool_unavailable(exc: Exception, request: ToolCallRequest) -> str | None:
    if isinstance(exc, RUN_LIMIT_ERRORS):
        return None
    logger.error(
        "tool_failed",
        exc_info=exc,
        extra={"tool": request.tool_call["name"]},
    )
    return TOOL_UNAVAILABLE
