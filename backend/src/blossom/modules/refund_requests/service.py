from uuid import UUID

from blossom.clients.policies import PoliciesClient
from blossom.clients.refund_rules import RefundRulesClient
from blossom.contracts.refund_requests import (
    CheckView,
    Citation,
    CitationView,
    ProposalOutcome,
    Recommendation,
    RefundProposal,
    RefundRequestView,
)
from blossom.contracts.refund_rules import RefundFacts, RuleEffect, RuleEvaluation
from blossom.core.logging import get_logger
from blossom.modules.refund_requests.errors import ProposalRejected
from blossom.modules.refund_requests.evidence_check import EvidenceChecker
from blossom.modules.refund_requests.repository import RefundRequestsRepository

logger = get_logger(__name__)


def _normalized(text: str) -> str:
    return " ".join(text.split()).casefold()


def _rule_checks(evaluation: RuleEvaluation) -> list[CheckView]:
    return [
        CheckView(
            source="rule",
            check_id=result.rule_id,
            effect=result.effect.value,
            reason_code=result.reason_code,
            requires_supervisor=result.requires_supervisor,
        )
        for result in evaluation.results
    ]


def _reject_if_inconsistent(
    proposal: RefundProposal, facts: RefundFacts, evaluation: RuleEvaluation
) -> None:
    if not facts.fees:
        raise ProposalRejected("fee_not_found")
    if set(proposal.fee_transaction_ids) != {fee.id for fee in facts.fees}:
        raise ProposalRejected("fee_mismatch")
    if evaluation.verdict is RuleEffect.REVIEW:
        raise ProposalRejected("rules_need_a_person")
    wants_refund = proposal.recommendation is Recommendation.REFUND
    if wants_refund and evaluation.verdict is RuleEffect.BLOCK:
        raise ProposalRejected("rules_block_refund")
    if not wants_refund and evaluation.verdict is RuleEffect.PASS:
        raise ProposalRejected("rules_allow_refund")


class RefundRequestsService:
    def __init__(
        self,
        repository: RefundRequestsRepository,
        rules: RefundRulesClient,
        policies: PoliciesClient,
        checker: EvidenceChecker,
    ) -> None:
        self._repository = repository
        self._rules = rules
        self._policies = policies
        self._checker = checker

    async def create(self, proposal: RefundProposal) -> ProposalOutcome:
        request_id = await self._repository.request_id_for_run(proposal.run_id)
        if request_id is None:
            try:
                request_id = await self._create_new(proposal)
            except ProposalRejected as rejection:
                return ProposalOutcome(rejection_code=rejection.reason_code)
        return ProposalOutcome(request=await self.view_by_id(request_id))

    async def view(self, case_id: UUID) -> RefundRequestView | None:
        request_id = await self._repository.latest_id_for_case(case_id)
        return await self.view_by_id(request_id) if request_id else None

    async def view_by_id(self, request_id: UUID) -> RefundRequestView | None:
        active_rule_set = await self._policies.active_rule_set()
        return await self._repository.view(request_id, active_rule_set.version)

    async def supersede_open(self, case_id: UUID) -> None:
        await self._repository.supersede_open(case_id)

    async def _create_new(self, proposal: RefundProposal) -> UUID:
        rule_set = await self._policies.active_rule_set()
        facts = await self._rules.build_facts(proposal.case_id, proposal.agent_confidence, rule_set)
        evaluation = self._rules.evaluate(facts, rule_set)
        _reject_if_inconsistent(proposal, facts, evaluation)
        citations, citation_checks = await self._verified_citations(proposal.citations)
        evidence_check = await self._checker.check(facts, proposal)
        await self._repository.supersede_open(proposal.case_id)
        request_id = await self._repository.insert(
            proposal,
            facts,
            evaluation,
            citations,
            [*_rule_checks(evaluation), evidence_check, *citation_checks],
        )
        logger.info(
            "refund_request_created",
            extra={"request_id": str(request_id), "recommendation": proposal.recommendation},
        )
        return request_id

    async def _verified_citations(
        self, citations: list[Citation]
    ) -> tuple[list[CitationView], list[CheckView]]:
        chunks = await self._policies.chunks([citation.chunk_id for citation in citations])
        verified: list[CitationView] = []
        for citation in citations:
            chunk = chunks.get(citation.chunk_id)
            if chunk is None or _normalized(citation.quote) not in _normalized(chunk.content):
                continue
            verified.append(
                CitationView(
                    chunk_id=chunk.chunk_id,
                    document_title=chunk.document_title,
                    heading=chunk.heading,
                    quote=citation.quote,
                )
            )
        if len(verified) == len(citations):
            return verified, []
        dropped_check = CheckView(
            source="citation",
            check_id="quotes_match_documents",
            effect="review",
            reason_code="citation_not_found",
        )
        return verified, [dropped_check]
