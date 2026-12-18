from typing import Protocol

from blossom.contracts.guardrails import GuardrailVerdict
from blossom.contracts.screening import ScreeningResult


class ScreeningClient(Protocol):
    async def screen(self, verdict: GuardrailVerdict) -> ScreeningResult: ...
