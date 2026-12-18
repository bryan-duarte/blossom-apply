from typing import ClassVar

from pydantic.dataclasses import dataclass

from blossom.prompts.prompt_dataclass_base import PromptDataclassBase


@dataclass(frozen=True, slots=True)
class HandOffToPersonToolPrompt(PromptDataclassBase):
    """The hand_off_to_person tool description. The model reads it to pick the tool."""

    version: ClassVar[int] = 1

    def _get_prompt(self) -> str:
        return (
            "Send the case to a team member without a request when you cannot decide safely; use "
            "it instead of create_refund_request, not after it. Pick reason_code: fee_not_found "
            "(no fee found), fee_ambiguous (the fee day is unclear), fraud_flag, "
            "rules_need_a_person, tool_unavailable (a tool failed), member_unclear (the message "
            "is unclear) or other. note is one short sentence for the team member, with no "
            "account numbers."
        )
