from blossom.contracts.decisions import NoulQuestion, Question
from blossom.contracts.refund_requests import CheckView, RefundProposal
from blossom.contracts.refund_rules import RefundFacts
from blossom.core.errors import TypedDecisionsUnavailable
from blossom.core.typed_decisions import TypedDecisionsClient

SUPPORTS = "facts_support_recommendation"
SUPPORTED_THRESHOLD = 0.7
UNSUPPORTED_THRESHOLD = 0.3
QUESTIONS: dict[str, Question] = {
    SUPPORTS: NoulQuestion(
        prompt=(
            "A credit union assistant recommends an action on a fee refund request. "
            "Do the facts clearly support the recommendation?"
        ),
        instructions="Answer yes only if the facts given here support the recommendation.",
    )
}


def _masked_state(facts: RefundFacts, proposal: RefundProposal) -> str:
    timeline = "; ".join(
        f"{entry.posting_ref[-4:]} {entry.kind} {entry.amount}" for entry in facts.day_timeline
    )
    return (
        f"Recommendation: {proposal.recommendation}. Summary: {proposal.summary}\n"
        f"Fee day order: {timeline or 'no fee found'}.\n"
        f"Deposits that day: {facts.same_day_deposits_total}. "
        f"Refunds in 12 months: {facts.refunds_last_12_months}. "
        f"Unpaid debts: {'yes' if facts.unpaid_debts > 0 else 'no'}. "
        f"Fraud flag: {'yes' if facts.fraud_flag else 'no'}."
    )


class EvidenceChecker:
    def __init__(self, typed_decisions: TypedDecisionsClient) -> None:
        self._typed_decisions = typed_decisions

    async def check(self, facts: RefundFacts, proposal: RefundProposal) -> CheckView:
        try:
            answers = await self._typed_decisions.decide(_masked_state(facts, proposal), QUESTIONS)
        except TypedDecisionsUnavailable:
            return CheckView(
                source="evidence_check",
                check_id=SUPPORTS,
                effect="not_run",
                reason_code="evidence_check_unavailable",
            )
        support = answers.probability(SUPPORTS, default=0.0)
        if support >= SUPPORTED_THRESHOLD:
            return CheckView(source="evidence_check", check_id=SUPPORTS, effect="pass")
        reason = (
            "evidence_check_disagrees" if support <= UNSUPPORTED_THRESHOLD else "evidence_unclear"
        )
        return CheckView(
            source="evidence_check", check_id=SUPPORTS, effect="review", reason_code=reason
        )
