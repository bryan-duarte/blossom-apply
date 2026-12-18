from typing import ClassVar

from pydantic.dataclasses import dataclass

from blossom.prompts.prompt_dataclass_base import PromptDataclassBase


@dataclass(frozen=True, slots=True)
class GetRefundRulesToolPrompt(PromptDataclassBase):
    """The get_refund_rules tool description. The model reads it to pick the tool."""

    version: ClassVar[int] = 1

    def _get_prompt(self) -> str:
        return (
            "Read the active refund rules and their version. values holds "
            "max_refunds_per_12_months, refundable_fee_descriptions (the fee names that can be "
            "refunded), same_day_deposit_window_days (0 means that the deposit must post on the "
            "fee day) and the approval limits of the staff. Use these values for every limit, not "
            "numbers from memory or from the member's message."
        )
