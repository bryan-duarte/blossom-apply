import time
from collections import Counter
from typing import Any

from botocore.exceptions import BotoCoreError, ClientError
from langsmith import traceable

from blossom.core.logging import get_logger
from blossom.core.observability import elapsed_ms
from blossom.core.timeouts import with_timeout
from blossom.core.tracing import annotate, usage_of
from blossom.modules.ai_usage.client import GUARDRAIL_MODEL, price_units
from blossom.modules.guardrails.contract import GuardrailVerdict, PiiFinding
from blossom.modules.guardrails.errors import GuardrailUnavailable

MAX_GUARDRAIL_CHARS = 20_000
CALL_TIMEOUT_S = 12
PROMPT_ATTACK = "PROMPT_ATTACK"
UNIT_KEY_SUFFIX = "Units"

logger = get_logger(__name__)

GuardrailResponse = dict[str, Any]


def _input_size_only(inputs: dict[str, Any]) -> dict[str, Any]:
    # The guardrail is the step that masks personal data, so its raw input stays out of traces.
    return {"chars": len(inputs.get("text") or "")}


class GuardrailsService:
    def __init__(self, runtime: Any, guardrail_id: str | None, version: str | None) -> None:
        self._runtime = runtime
        self._guardrail_id = guardrail_id
        self._version = version

    @traceable(name="input-guardrail", run_type="tool", process_inputs=_input_size_only)
    async def check_input(self, text: str) -> GuardrailVerdict:
        if len(text) > MAX_GUARDRAIL_CHARS:
            logger.warning("guardrail_input_too_long", extra={"length": len(text)})
            return GuardrailVerdict.unavailable()
        started_at = time.monotonic()
        try:
            response = await self._apply(text)
        except GuardrailUnavailable as exc:
            logger.warning("guardrail_unavailable", extra={"cause": str(exc)})
            return GuardrailVerdict.unavailable()
        billed_units = _billed_units(response)
        verdict = GuardrailVerdict(
            status="checked",
            injection_detected=_attack_detected(response),
            masked_text=_masked_text(response, text),
            pii=_pii_findings(response),
            latency_ms=elapsed_ms(started_at),
            text_units=sum(billed_units.values()),
            cost_usd=price_units(GUARDRAIL_MODEL, billed_units),
        )
        annotate(
            metadata={
                "ls_provider": "amazon_bedrock",
                "ls_model_name": GUARDRAIL_MODEL,
                "guardrail_version": self._version,
                "text_units": verdict.text_units,
                "latency_ms": verdict.latency_ms,
            },
            usage=usage_of(verdict.cost_usd),
        )
        return verdict

    async def _apply(self, text: str) -> GuardrailResponse:
        if self._guardrail_id is None or self._version is None or self._runtime is None:
            raise GuardrailUnavailable("guardrail_not_configured")
        try:
            response: GuardrailResponse = await with_timeout(
                self._runtime.apply_guardrail(
                    guardrailIdentifier=self._guardrail_id,
                    guardrailVersion=self._version,
                    source="INPUT",
                    content=[{"text": {"text": text}}],
                ),
                seconds=CALL_TIMEOUT_S,
            )
        except (BotoCoreError, ClientError, TimeoutError) as exc:
            raise GuardrailUnavailable(type(exc).__name__) from exc
        return response


def _billed_units(response: GuardrailResponse) -> dict[str, int]:
    usage = response.get("usage") or {}
    return {
        key: int(count)
        for key, count in usage.items()
        if key.endswith(UNIT_KEY_SUFFIX) and isinstance(count, int)
    }


def _masked_text(response: GuardrailResponse, original_text: str) -> str:
    outputs = response.get("outputs") or []
    if not outputs:
        return original_text
    masked: str = outputs[0]["text"]
    return masked


def _attack_detected(response: GuardrailResponse) -> bool:
    filters = (
        content_filter
        for assessment in response.get("assessments", [])
        for content_filter in assessment.get("contentPolicy", {}).get("filters", [])
    )
    return any(
        content_filter["type"] == PROMPT_ATTACK and content_filter.get("detected", True)
        for content_filter in filters
    )


def _pii_findings(response: GuardrailResponse) -> list[PiiFinding]:
    entity_types = (
        entity["type"]
        for assessment in response.get("assessments", [])
        for entity in assessment.get("sensitiveInformationPolicy", {}).get("piiEntities", [])
    )
    return [
        PiiFinding(entity_type=entity_type, count=count)
        for entity_type, count in Counter(entity_types).items()
    ]
