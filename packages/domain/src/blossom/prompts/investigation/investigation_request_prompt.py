from datetime import date
from typing import ClassVar

from pydantic.dataclasses import dataclass

from blossom.prompts.prompt_dataclass_base import PromptDataclassBase, readable_date


@dataclass(frozen=True, slots=True)
class InvestigationRequestPrompt(PromptDataclassBase):
    """User message that starts an investigation run. It carries today's date, so the
    system prompt stays the same every day."""

    version: ClassVar[int] = 1

    today: date

    def _get_prompt(self) -> str:
        return (
            f"Today is {readable_date(self.today)}. Investigate this fee refund case and "
            "prepare a refund request or a handoff."
        )
