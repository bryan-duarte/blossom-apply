from typing import ClassVar

from pydantic.dataclasses import dataclass

from blossom.prompts.prompt_dataclass_base import PromptDataclassBase


@dataclass(frozen=True, slots=True)
class GetMemberStandingToolPrompt(PromptDataclassBase):
    """The get_member_standing tool description. The model reads it to pick the tool."""

    version: ClassVar[int] = 1

    def _get_prompt(self) -> str:
        return (
            "Check the standing of the member: in_good_standing, has_unpaid_debts and fraud_flag. "
            "Unpaid debts give a decline. A fraud flag sends the case to a person: call "
            "hand_off_to_person with the reason fraud_flag. member_since_year is background only "
            "and does not change the decision."
        )
