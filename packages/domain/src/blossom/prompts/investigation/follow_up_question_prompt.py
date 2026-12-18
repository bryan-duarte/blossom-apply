from datetime import date
from typing import ClassVar

from pydantic.dataclasses import dataclass

from blossom.prompts.prompt_dataclass_base import PromptDataclassBase, readable_date


@dataclass(frozen=True, slots=True)
class FollowUpQuestionPrompt(PromptDataclassBase):
    """User message for a team member's follow-up question. A follow-up can come on a later
    day in the same conversation, so it gives the date again."""

    version: ClassVar[int] = 2

    today: date
    question: str

    def _get_prompt(self) -> str:
        return (
            f"Today is {readable_date(self.today)}. A team member asks about this case: "
            f"{self.question}\n\nIf the question is about a credit union rule, ask the "
            "policy-researcher for the exact sentences first, also when you quoted a rule "
            "before. Answer with every fact of those sentences that the question asks for."
        )
