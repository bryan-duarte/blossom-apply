from typing import ClassVar

from pydantic.dataclasses import dataclass

from blossom.prompts.prompt_dataclass_base import PromptDataclassBase


@dataclass(frozen=True, slots=True)
class GetRefundHistoryToolPrompt(PromptDataclassBase):
    """The get_refund_history tool description. The model reads it to pick the tool."""

    version: ClassVar[int] = 1

    def _get_prompt(self) -> str:
        return (
            "List the fee refunds that the member got in the 12 months before the fee, with the "
            "date, the amount and the description of each refund. Each entry is one refund "
            "payment, and one payment refunds all the fees of one day. Compare the number of "
            "entries with max_refunds_per_12_months from get_refund_rules to know if the refund "
            "limit is reached."
        )
