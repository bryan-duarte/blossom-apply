from typing import Protocol

from blossom.modules.guardrails.contract import GuardrailVerdict
from blossom.modules.screening.contract import ScreeningResult


class ScreeningClient(Protocol):
    async def screen(self, verdict: GuardrailVerdict) -> ScreeningResult: ...
