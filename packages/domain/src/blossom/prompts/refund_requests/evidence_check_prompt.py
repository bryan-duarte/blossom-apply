from typing import ClassVar

from pydantic.dataclasses import dataclass

from blossom.core.decision_questions import NoulQuestion, Question
from blossom.modules.refund_requests.contract import RefundProposal
from blossom.modules.refund_rules.contract import RefundFacts
from blossom.prompts.prompt_dataclass_base import QuestionsPromptBase

SUPPORTS = "facts_support_recommendation"
EVIDENCE_CHECK_QUESTIONS: dict[str, Question] = {
    SUPPORTS: NoulQuestion(
        prompt=(
            "A credit union assistant recommends an action on a fee refund request. "
            "Do the facts clearly support the recommendation?"
        ),
        instructions="Answer yes only if the facts given here support the recommendation.",
    )
}


@dataclass(frozen=True, slots=True)
class EvidenceCheckPrompt(QuestionsPromptBase):
    """Jev checks a second time that the facts support the agent's recommendation.

    The text keeps only the last 4 characters of each posting reference.
    """

    version: ClassVar[int] = 1
    questions: ClassVar[dict[str, Question]] = EVIDENCE_CHECK_QUESTIONS

    facts: RefundFacts
    proposal: RefundProposal

    def _get_prompt(self) -> str:
        timeline = "; ".join(
            f"{entry.posting_ref[-4:]} {entry.kind} {entry.amount}"
            for entry in self.facts.day_timeline
        )
        return (
            f"Recommendation: {self.proposal.recommendation}. Summary: {self.proposal.summary}\n"
            f"Fee day order: {timeline or 'no fee found'}.\n"
            f"Deposits that day: {self.facts.same_day_deposits_total}. "
            f"Refunds in 12 months: {self.facts.refunds_last_12_months}. "
            f"Unpaid debts: {'yes' if self.facts.unpaid_debts > 0 else 'no'}. "
            f"Fraud flag: {'yes' if self.facts.fraud_flag else 'no'}."
        )
