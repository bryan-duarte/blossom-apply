from collections import Counter
from typing import Any

from botocore.exceptions import BotoCoreError, ClientError

from blossom.contracts.guardrails import GuardrailVerdict, PiiFinding
from blossom.core.logging import get_logger
from blossom.core.timeouts import with_timeout
from blossom.modules.guardrails.errors import GuardrailUnavailable

MAX_CHUNK_CHARS = 20_000
CALL_TIMEOUT_S = 12
PROMPT_ATTACK = "PROMPT_ATTACK"

logger = get_logger(__name__)

GuardrailResponse = dict[str, Any]


class GuardrailsService:
    def __init__(self, runtime: Any, guardrail_id: str | None, version: str | None) -> None:
        self._runtime = runtime
        self._guardrail_id = guardrail_id
        self._version = version

    async def check_input(self, text: str) -> GuardrailVerdict:
        chunks = [
            text[start : start + MAX_CHUNK_CHARS] for start in range(0, len(text), MAX_CHUNK_CHARS)
        ]
        try:
            responses = [await self._apply(chunk) for chunk in chunks]
        except GuardrailUnavailable as exc:
            logger.warning("guardrail_unavailable", extra={"cause": str(exc)})
            return GuardrailVerdict.unavailable()
        masked_chunks = [
            _masked_text(response, chunk) for response, chunk in zip(responses, chunks, strict=True)
        ]
        return GuardrailVerdict(
            status="checked",
            injection_detected=any(_attack_detected(response) for response in responses),
            masked_text="".join(masked_chunks),
            pii=_pii_findings(responses),
        )

    async def _apply(self, chunk: str) -> GuardrailResponse:
        if self._guardrail_id is None or self._version is None or self._runtime is None:
            raise GuardrailUnavailable("guardrail_not_configured")
        try:
            response: GuardrailResponse = await with_timeout(
                self._runtime.apply_guardrail(
                    guardrailIdentifier=self._guardrail_id,
                    guardrailVersion=self._version,
                    source="INPUT",
                    content=[{"text": {"text": chunk}}],
                ),
                seconds=CALL_TIMEOUT_S,
            )
        except (BotoCoreError, ClientError, TimeoutError) as exc:
            raise GuardrailUnavailable(type(exc).__name__) from exc
        return response


def _masked_text(response: GuardrailResponse, original_chunk: str) -> str:
    outputs = response.get("outputs") or []
    if not outputs:
        return original_chunk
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


def _pii_findings(responses: list[GuardrailResponse]) -> list[PiiFinding]:
    entity_types = (
        entity["type"]
        for response in responses
        for assessment in response.get("assessments", [])
        for entity in assessment.get("sensitiveInformationPolicy", {}).get("piiEntities", [])
    )
    return [
        PiiFinding(entity_type=entity_type, count=count)
        for entity_type, count in Counter(entity_types).items()
    ]
