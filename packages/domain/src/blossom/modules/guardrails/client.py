from typing import Protocol

from blossom.modules.guardrails.contract import GuardrailVerdict


class GuardrailsClient(Protocol):
    async def check_input(self, text: str) -> GuardrailVerdict: ...
