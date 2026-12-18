from typing import Protocol

from blossom.contracts.guardrails import GuardrailVerdict


class GuardrailsClient(Protocol):
    async def check_input(self, text: str) -> GuardrailVerdict: ...
