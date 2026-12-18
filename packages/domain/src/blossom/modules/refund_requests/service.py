from uuid import UUID

from blossom.core.db.engines import UnitOfWork
from blossom.core.logging import get_logger
from blossom.modules.cases.client import CasesClient
from blossom.modules.cases.contract import CLOSED_FOR_NEW_REQUESTS
from blossom.modules.policies.client import PoliciesClient
from blossom.modules.policies.contract import RuleSet
from blossom.modules.refund_requests.contract import (
    CheckView,
    Citation,
    CitationView,
    ProposalOutcome,
    Recommendation,
    RefundProposal,
)
from blossom.modules.refund_requests.errors import ProposalRejected
from blossom.modules.refund_requests.evidence_check import EvidenceChecker
from blossom.modules.refund_requests.repository import RefundRequestsRepository
from blossom.modules.refund_requests.views import RefundRequestViews
from blossom.modules.refund_rules.client import RefundRulesClient
from blossom.modules.refund_rules.contract import RefundFacts, RuleEffect, RuleEvaluation
from blossom.modules.refunds.client import RefundedFeesClient

logger = get_logger(__name__)


def _normalized(text: str) -> str:
    return " ".join(text.split()).casefold()


def _rule_checks(evaluation: RuleEvaluation) -> list[CheckView]:
    return [
        CheckView(
            source="rule",
            check_id=rule_result.rule_id,
            effect=rule_result.effect.value,
            reason_code=rule_result.reason_code,
            requires_supervisor=rule_result.requires_supervisor,
        )
        for rule_result in evaluation.results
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
        agent_unit_of_work: UnitOfWork,
        cases: CasesClient,
        repository: RefundRequestsRepository,
        views: RefundRequestViews,
        rules: RefundRulesClient,
        policies: PoliciesClient,
        checker: EvidenceChecker,
        refunded_fees: RefundedFeesClient,
    ) -> None:
        self._agent_unit_of_work = agent_unit_of_work
        self._cases = cases
        self._repository = repository
        self._views = views
        self._rules = rules
        self._policies = policies
        self._checker = checker
        self._refunded_fees = refunded_fees

    async def create(
        self, proposal: RefundProposal, prepared: tuple[RefundFacts, RuleSet] | None = None
    ) -> ProposalOutcome:
        """prepared: facts the caller already built for this case, and the rules they used."""
        request_id = await self._repository.request_id_for_run(proposal.run_id)
        if request_id is None:
            try:
                request_id = await self._create_new(proposal, prepared)
            except ProposalRejected as rejection:
                return ProposalOutcome(rejection_code=rejection.reason_code)
        return ProposalOutcome(request=await self._views.view_by_id(request_id))

    async def _create_new(
        self, proposal: RefundProposal, prepared: tuple[RefundFacts, RuleSet] | None
    ) -> UUID:
        if prepared is None:
            rule_set = await self._policies.active_rule_set()
            facts = await self._rules.build_facts(
                proposal.case_id, proposal.agent_confidence, rule_set
            )
        else:
            known_facts, rule_set = prepared
            facts = known_facts.model_copy(update={"agent_confidence": proposal.agent_confidence})
        evaluation = self._rules.evaluate(facts, rule_set)
        _reject_if_inconsistent(proposal, facts, evaluation)
        citations, citation_checks = await self._verified_citations(proposal.citations)
        evidence_check = await self._checker.check(facts, proposal)
        # The agent role writes the request: app_rw cannot insert one.
        async with self._agent_unit_of_work.transaction() as session:
            case = await self._cases.hold(session, proposal.case_id)
            if case is None or case.status in CLOSED_FOR_NEW_REQUESTS:
                raise ProposalRejected("case_not_open_for_request")
            if await self._repository.has_approved(session, proposal.case_id):
                raise ProposalRejected("already_decided")
            if await self._refunded_fees.fees_already_refunded(
                session, proposal.fee_transaction_ids
            ):
                raise ProposalRejected("fee_already_refunded")
            await self._repository.supersede_open(session, proposal.case_id)
            request_id = await self._repository.insert_as_agent(
                session,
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
