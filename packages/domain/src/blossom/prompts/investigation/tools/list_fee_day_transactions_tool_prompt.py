from typing import ClassVar

from pydantic.dataclasses import dataclass

from blossom.prompts.prompt_dataclass_base import PromptDataclassBase


@dataclass(frozen=True, slots=True)
class ListFeeDayTransactionsToolPrompt(PromptDataclassBase):
    """The list_fee_day_transactions tool description. The model reads it to pick the tool."""

    version: ClassVar[int] = 1

    def _get_prompt(self) -> str:
        return (
            "Find the fee that the member chose, or else the latest fee in the 30 days before the "
            "message, and list all transactions of that fee day in posting order. The nightly "
            "processing posts payments first, then fees, then deposits, so a deposit of the fee "
            "day nearly always posts after the fee; this is the normal case. deposits_that_day "
            "holds only the deposits that count for the fee day, and the deposit covered the "
            "payments when it is at least payments_before_fees minus balance_before_payments. "
            "fee_transaction_ids lists every fee of the fee day; fee_day is empty when no fee was "
            "found, and days_with_fees_in_last_30_days above 1 means that the member possibly "
            "means a different day."
        )
