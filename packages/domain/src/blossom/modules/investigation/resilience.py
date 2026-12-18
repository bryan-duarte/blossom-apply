from typing import Any

from anthropic import APIConnectionError, APIStatusError
from langchain.agents.middleware import (
    AgentMiddleware,
    ModelFallbackMiddleware,
    ModelRetryMiddleware,
)
from langchain_core.language_models import BaseChatModel

from blossom.core.settings import AgentSettings

TRANSIENT_STATUS = frozenset({408, 429, 500, 502, 503, 504, 529})
BUSY_STATUS = frozenset({429, 529})
MODEL_RETRY_FIRST_DELAY_S = 1.0
MODEL_RETRY_MAX_DELAY_S = 8.0
BACKOFF_FACTOR = 2.0

Layers = list[AgentMiddleware[Any, Any, Any]]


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
