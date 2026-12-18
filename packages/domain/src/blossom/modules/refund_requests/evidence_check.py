from langsmith import traceable

from blossom.core.decision_questions import DecisionAnswers
from blossom.core.errors import TypedDecisionsUnavailable
from blossom.core.typed_decisions import TypedDecisionsClient
from blossom.modules.ai_usage.client import AiUsageClient, jev_usage
from blossom.modules.ai_usage.contract import AiStep
from blossom.modules.refund_requests.contract import CheckView, RefundProposal
from blossom.modules.refund_rules.contract import RefundFacts
from blossom.prompts.refund_requests.evidence_check_prompt import SUPPORTS, EvidenceCheckPrompt

SUPPORTED_THRESHOLD = 0.7
UNSUPPORTED_THRESHOLD = 0.3


class EvidenceChecker:
    def __init__(self, typed_decisions: TypedDecisionsClient, usage: AiUsageClient) -> None:
        self._typed_decisions = typed_decisions
        self._usage = usage

    @traceable(name="evidence-check")
    async def check(self, facts: RefundFacts, proposal: RefundProposal) -> CheckView:
        try:
            prompt = EvidenceCheckPrompt(facts=facts, proposal=proposal)
            answers = await self._typed_decisions.decide(prompt.prompt_str, prompt.questions)
        except TypedDecisionsUnavailable:
            return CheckView(
                source="evidence_check",
                check_id=SUPPORTS,
                effect="not_run",
                reason_code="evidence_check_unavailable",
            )
        await self._record_usage(proposal, answers)
        support = answers.probability(SUPPORTS, default=0.0)
        if support >= SUPPORTED_THRESHOLD:
            return CheckView(source="evidence_check", check_id=SUPPORTS, effect="pass")
        reason = (
            "evidence_check_disagrees" if support <= UNSUPPORTED_THRESHOLD else "evidence_unclear"
        )
        return CheckView(
            source="evidence_check", check_id=SUPPORTS, effect="review", reason_code=reason
        )

    async def _record_usage(self, proposal: RefundProposal, answers: DecisionAnswers) -> None:
        if answers.served_model is None:
            return
        await self._usage.record(
            jev_usage(
                proposal.case_id,
                AiStep.EVIDENCE_CHECK,
                answers.served_model,
                answers.cost_usd,
                answers.latency_ms,
                run_id=proposal.run_id,
            )
        )
