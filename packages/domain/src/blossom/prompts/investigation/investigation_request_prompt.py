from datetime import date
from typing import ClassVar

from pydantic.dataclasses import dataclass

from blossom.prompts.prompt_dataclass_base import PromptDataclassBase, readable_date

REPLY_LANGUAGE_NAMES = {"en": "English", "es": "Spanish"}
DEFAULT_REPLY_LANGUAGE = "English"


@dataclass(frozen=True, slots=True)
class InvestigationRequestPrompt(PromptDataclassBase):
    """User message that starts an investigation run. It carries today's date, so the
    system prompt stays the same every day."""

    version: ClassVar[int] = 2

    today: date
    member_language: str | None

    def _get_prompt(self) -> str:
        reply_language = REPLY_LANGUAGE_NAMES.get(
            self.member_language or "", DEFAULT_REPLY_LANGUAGE
        )
        return (
            f"Today is {readable_date(self.today)}. Investigate this fee refund case and "
            f"prepare a refund request or a handoff. Write the draft reply in {reply_language}."
        )
