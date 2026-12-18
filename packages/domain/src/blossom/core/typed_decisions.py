import asyncio
import time
from decimal import Decimal, InvalidOperation
from typing import Any

import httpx
from langsmith import traceable
from tenacity import (
    AsyncRetrying,
    RetryCallState,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential_jitter,
)

from blossom.core.decision_questions import (
    ChoiceAnswer,
    DecisionAnswers,
    JevPayload,
    Question,
)
from blossom.core.errors import TypedDecisionsUnavailable
from blossom.core.logging import get_logger
from blossom.core.observability import elapsed_ms
from blossom.core.tracing import annotate, usage_of

DECISIONS_PATH = "/api/v1/decisions"
RETRYABLE_STATUS = frozenset({429, 503, 529})
MAX_ATTEMPTS = 3
MAX_RETRY_WAIT_S = 4.0
JEV_PROVIDER = "openrouter"
exponential_backoff = wait_exponential_jitter(initial=0.5, max=MAX_RETRY_WAIT_S)

logger = get_logger(__name__)


def _is_retryable(exc: BaseException) -> bool:
    return isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code in RETRYABLE_STATUS


def _retry_after_or_backoff(retry_state: RetryCallState) -> float:
    failure = retry_state.outcome.exception() if retry_state.outcome else None
    if isinstance(failure, httpx.HTTPStatusError):
        retry_after = failure.response.headers.get("retry-after", "")
        if retry_after.isdigit():
            return min(float(retry_after), MAX_RETRY_WAIT_S)
    return exponential_backoff(retry_state)


class TypedDecisionsClient:
    def __init__(
        self, http: httpx.AsyncClient, api_key: str | None, model: str, timeout_s: float
    ) -> None:
        self._http = http
        self._api_key = api_key
        self._model = model
        self._timeout_s = timeout_s

    @traceable(name="jev-decision", run_type="llm")
    async def decide(self, state: str, questions: dict[str, Question]) -> DecisionAnswers:
        if self._api_key is None:
            raise TypedDecisionsUnavailable("jev_not_configured")
        body = {
            "model": self._model,
            "state": state,
            "questions": {key: question.model_dump() for key, question in questions.items()},
        }
        started_at = time.monotonic()
        try:
            async with asyncio.timeout(self._timeout_s):
                payload = await self._post_with_retries(body)
        # ValueError: a body that is not JSON. The caller treats it as an outage, not a crash.
        except (httpx.HTTPError, TimeoutError, ValueError) as exc:
            raise TypedDecisionsUnavailable(type(exc).__name__) from exc
        answers = _answers_from_wire(payload, elapsed_ms(started_at))
        usage = payload.get("usage") or {}
        annotate(
            metadata={
                "ls_provider": JEV_PROVIDER,
                "ls_model_name": answers.served_model or self._model,
                "latency_ms": answers.latency_ms,
            },
            usage=usage_of(
                answers.cost_usd, usage.get("prompt_tokens"), usage.get("completion_tokens")
            ),
        )
        logger.info(
            "jev_decision", extra={"model": answers.served_model, "cost_usd": answers.cost_usd}
        )
        return answers

    async def _post_with_retries(self, body: dict[str, Any]) -> JevPayload:
        async for attempt in AsyncRetrying(
            retry=retry_if_exception(_is_retryable),
            stop=stop_after_attempt(MAX_ATTEMPTS),
            wait=_retry_after_or_backoff,
            reraise=True,
        ):
            with attempt:
                response = await self._http.post(
                    DECISIONS_PATH,
                    json=body,
                    headers={"Authorization": f"Bearer {self._api_key}"},
                )
                response.raise_for_status()
        payload: JevPayload = response.json()
        return payload


def _answers_from_wire(payload: JevPayload, latency_ms: int) -> DecisionAnswers:
    noul: dict[str, float] = {}
    choices: dict[str, ChoiceAnswer] = {}
    for key, answer in (payload.get("answers") or {}).items():
        if not isinstance(answer, dict):
            continue
        if answer.get("type") == "noul" and isinstance(answer.get("noul"), int | float):
            noul[key] = float(answer["noul"])
        elif answer.get("type") == "choice" and isinstance(answer.get("choice"), str):
            probabilities = answer.get("probabilities") or {}
            choices[key] = ChoiceAnswer(
                choice=answer["choice"],
                probability=float(probabilities.get(answer["choice"], 0.0)),
            )
    return DecisionAnswers(
        noul=noul,
        choices=choices,
        served_model=payload.get("model"),
        cost_usd=_cost(payload),
        latency_ms=latency_ms,
    )


def _cost(payload: JevPayload) -> Decimal | None:
    raw_cost = (payload.get("usage") or {}).get("cost")
    try:
        return Decimal(str(raw_cost)) if raw_cost is not None else None
    except InvalidOperation:
        return None
