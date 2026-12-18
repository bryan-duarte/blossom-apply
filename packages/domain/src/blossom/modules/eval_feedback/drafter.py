import time
from typing import Any

from anthropic import APIError, AsyncAnthropic
from anthropic.types import ToolParam
from langsmith.wrappers import wrap_anthropic
from pydantic import ValidationError

from blossom.core.observability import elapsed_ms
from blossom.core.settings import AgentSettings
from blossom.modules.eval_feedback.contract import GoldenDraft
from blossom.modules.eval_feedback.errors import DrafterUnavailable
from blossom.modules.eval_feedback.schemas import DraftOutcome
from blossom.prompts.eval_feedback.golden_case_drafter_prompt import SUBMIT_GOLDEN_FIELDS

MAX_OUTPUT_TOKENS = 1500
SUBMIT_TOOL: ToolParam = {
    "name": SUBMIT_GOLDEN_FIELDS,
    "description": "Submit the expected result, the description and the rationale of the case.",
    "input_schema": GoldenDraft.model_json_schema(),
}


class GoldenCaseDrafter:
    """The drafting model writes the golden fields through one forced tool call."""

    def __init__(self, client: AsyncAnthropic | None, model: str, timeout_s: float) -> None:
        self._client = client
        self._model = model
        self._timeout_s = timeout_s

    @classmethod
    def from_settings(cls, settings: AgentSettings) -> "GoldenCaseDrafter":
        api_key = settings.api_key.get_secret_value() if settings.api_key else None
        client = (
            wrap_anthropic(
                AsyncAnthropic(api_key=api_key, max_retries=0), chat_name="golden-case-drafter"
            )
            if api_key
            else None
        )
        return cls(client, settings.feedback_model, settings.call_timeout_s)

    @property
    def is_configured(self) -> bool:
        return self._client is not None

    async def draft(self, prompt: str) -> DraftOutcome:
        if self._client is None:
            raise DrafterUnavailable("drafter_not_configured")
        started_at = time.monotonic()
        try:
            message = await self._client.messages.create(
                model=self._model,
                max_tokens=MAX_OUTPUT_TOKENS,
                messages=[{"role": "user", "content": prompt}],
                tools=[SUBMIT_TOOL],
                tool_choice={"type": "tool", "name": SUBMIT_GOLDEN_FIELDS},
                timeout=self._timeout_s,
            )
        except APIError as exc:
            raise DrafterUnavailable(type(exc).__name__) from exc
        tool_input = next(
            (block.input for block in message.content if block.type == "tool_use"), None
        )
        usage = message.usage
        return DraftOutcome(
            draft=_valid_draft(tool_input),
            model=message.model,
            uncached_input_tokens=usage.input_tokens,
            cache_read_tokens=usage.cache_read_input_tokens or 0,
            cache_write_tokens=usage.cache_creation_input_tokens or 0,
            output_tokens=usage.output_tokens,
            latency_ms=elapsed_ms(started_at),
        )

    async def close(self) -> None:
        if self._client is not None:
            await self._client.close()


def _valid_draft(tool_input: Any) -> GoldenDraft | None:
    try:
        return GoldenDraft.model_validate(tool_input)
    except ValidationError:
        return None
