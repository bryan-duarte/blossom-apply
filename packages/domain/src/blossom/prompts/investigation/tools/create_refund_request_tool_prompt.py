from typing import ClassVar

from pydantic.dataclasses import dataclass

from blossom.prompts.prompt_dataclass_base import PromptDataclassBase


@dataclass(frozen=True, slots=True)
class CreateRefundRequestToolPrompt(PromptDataclassBase):
    """The create_refund_request tool description. The model reads it to pick the tool."""

    version: ClassVar[int] = 1

    def _get_prompt(self) -> str:
        return (
            "Save your refund or decline request for the team member, who approves or rejects it; "
            "call it once, after you have the facts, the rules and the policy quotes. "
            "recommendation is refund or decline, and fee_transaction_ids lists all the fee ids "
            "of the fee day. summary is a short explanation for the team member in plain words, "
            "with no ids or account numbers, and confidence (0 to 1) is how sure you are about "
            "the facts and the rules. citations are the chunk_id and the exact quote that the "
            "policy-researcher returned, and draft_reply is the final message to the member. If "
            "the result starts with 'Rejected', correct the proposal once when the reason is "
            "clear, or else call hand_off_to_person."
        )
