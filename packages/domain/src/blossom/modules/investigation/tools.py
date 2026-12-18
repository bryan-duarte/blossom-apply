from typing import Annotated, Any
from uuid import UUID

from langchain.tools import ToolRuntime
from langchain_core.tools import BaseTool, StructuredTool
from pydantic import BaseModel, Field

from blossom.core.messages import message_for
from blossom.core.redaction import redact
from blossom.modules.cases.client import CasesClient
from blossom.modules.investigation.contract import RunOutcome, RunStatus
from blossom.modules.investigation.facts_cache import RunFactsCache
from blossom.modules.investigation.outcomes import RunOutcomes
from blossom.modules.investigation.schemas import (
    CaseForAgent,
    DayEntry,
    FeeDay,
    HandoffReason,
    MemberStanding,
    PastRefund,
)
from blossom.modules.members.client import MembersClient
from blossom.modules.policies.client import PoliciesClient
from blossom.modules.policies.contract import RuleSet
from blossom.modules.refund_requests.client import RefundRequestsClient
from blossom.modules.refund_requests.contract import Citation, Recommendation, RefundProposal
from blossom.modules.refund_rules.client import RefundRulesClient
from blossom.modules.refund_rules.contract import RefundFacts
from blossom.prompts.investigation.tools.create_refund_request_tool_prompt import (
    CreateRefundRequestToolPrompt,
)
from blossom.prompts.investigation.tools.get_case_tool_prompt import GetCaseToolPrompt
from blossom.prompts.investigation.tools.get_member_standing_tool_prompt import (
    GetMemberStandingToolPrompt,
)
from blossom.prompts.investigation.tools.get_refund_history_tool_prompt import (
    GetRefundHistoryToolPrompt,
)
from blossom.prompts.investigation.tools.get_refund_rules_tool_prompt import (
    GetRefundRulesToolPrompt,
)
from blossom.prompts.investigation.tools.hand_off_to_person_tool_prompt import (
    HandOffToPersonToolPrompt,
)
from blossom.prompts.investigation.tools.list_fee_day_transactions_tool_prompt import (
    ListFeeDayTransactionsToolPrompt,
)
from blossom.prompts.investigation.tools.search_policies_tool_prompt import SearchPoliciesToolPrompt
from blossom.prompts.prompt_dataclass_base import PromptDataclassBase

DEFAULT_SEARCH_RESULTS = 5
MAX_SEARCH_RESULTS = 8
FACTS_ONLY_CONFIDENCE = 0.0
TOOL_UNAVAILABLE = (
    "This information is not available right now. Call hand_off_to_person with "
    "reason tool_unavailable."
)


def _run_ids(runtime: ToolRuntime) -> tuple[UUID, UUID]:
    configurable = runtime.config.get("configurable", {})
    return UUID(str(configurable["case_id"])), UUID(str(configurable["run_id"]))


def _json(model: BaseModel | list[Any]) -> str:
    if isinstance(model, list):
        return "[" + ",".join(entry.model_dump_json() for entry in model) + "]"
    return model.model_dump_json()


class InvestigationTools:
    def __init__(
        self,
        cases: CasesClient,
        rules: RefundRulesClient,
        policies: PoliciesClient,
        members: MembersClient,
        requests: RefundRequestsClient,
        outcomes: RunOutcomes,
        facts_cache: RunFactsCache,
    ) -> None:
        self._cases = cases
        self._rules = rules
        self._policies = policies
        self._members = members
        self._requests = requests
        self._outcomes = outcomes
        self._facts_cache = facts_cache

    def main_tools(self) -> list[BaseTool]:
        return [
            self._tool(self.get_case, GetCaseToolPrompt()),
            self._tool(self.list_fee_day_transactions, ListFeeDayTransactionsToolPrompt()),
            self._tool(self.get_refund_history, GetRefundHistoryToolPrompt()),
            self._tool(self.get_member_standing, GetMemberStandingToolPrompt()),
            self._tool(self.get_refund_rules, GetRefundRulesToolPrompt()),
            self._tool(self.create_refund_request, CreateRefundRequestToolPrompt()),
            self._tool(self.hand_off_to_person, HandOffToPersonToolPrompt()),
        ]

    def policy_tools(self) -> list[BaseTool]:
        return [self._tool(self.search_policies, SearchPoliciesToolPrompt())]

    @staticmethod
    def _tool(function: Any, description: PromptDataclassBase) -> BaseTool:
        return StructuredTool.from_function(
            coroutine=function, name=function.__name__, description=description.prompt_str
        )

    async def get_case(self, runtime: ToolRuntime) -> str:
        case_id, _ = _run_ids(runtime)
        case = await self._cases.find(case_id)
        if case is None:
            return TOOL_UNAVAILABLE
        return _json(
            CaseForAgent(
                masked_message=case.masked_body,
                topic=case.topic,
                language=case.language,
                risk_reasons=[reason.reason_code for reason in case.risk_reasons],
            )
        )

    async def list_fee_day_transactions(self, runtime: ToolRuntime) -> str:
        facts = await self._facts(runtime)
        return _json(
            FeeDay(
                fee_day=facts.fee_day,
                fee_transaction_ids=[fee.id for fee in facts.fees],
                days_with_fees_in_last_30_days=facts.fee_days_in_window,
                posting_order=[
                    DayEntry(
                        transaction_id=entry.id,
                        kind=entry.kind,
                        description=entry.description,
                        amount=entry.amount,
                        balance_after=entry.balance_after,
                        posting_order=entry.posting_ref,
                    )
                    for entry in facts.day_timeline
                ],
                payments_before_fees=facts.payments_before_fee_total,
                balance_before_payments=facts.balance_before_payments,
                deposits_that_day=facts.same_day_deposits_total,
            )
        )

    async def get_refund_history(self, runtime: ToolRuntime) -> str:
        facts = await self._facts(runtime)
        return _json(
            [
                PastRefund(
                    posted_on=refund.date, amount=refund.amount, description=refund.description
                )
                for refund in facts.refund_history
            ]
        )

    async def get_member_standing(self, runtime: ToolRuntime) -> str:
        case_id, _ = _run_ids(runtime)
        case = await self._cases.find(case_id)
        if case is None:
            return TOOL_UNAVAILABLE
        profile = await self._members.profile(case.member_id)
        return _json(
            MemberStanding(
                in_good_standing=profile.in_good_standing,
                has_unpaid_debts=profile.unpaid_debts > 0,
                fraud_flag=profile.fraud_flag,
                member_since_year=profile.member_since.year,
            )
        )

    async def get_refund_rules(self, runtime: ToolRuntime) -> str:
        rule_set = await self._policies.active_rule_set()
        return rule_set.model_dump_json(include={"version", "values"})

    async def search_policies(
        self,
        query: Annotated[str, Field(min_length=2, max_length=200)],
        runtime: ToolRuntime,
        top: Annotated[int, Field(ge=1, le=MAX_SEARCH_RESULTS)] = DEFAULT_SEARCH_RESULTS,
    ) -> str:
        hits = await self._policies.search(query, top)
        # Leave the document UUID out: the agent cited it as a chunk id, which
        # create_refund_request rejects.
        return "[" + ",".join(hit.model_dump_json(exclude={"document_id"}) for hit in hits) + "]"

    async def create_refund_request(
        self,
        recommendation: Recommendation,
        fee_transaction_ids: Annotated[list[int], Field(min_length=1, max_length=5)],
        summary: Annotated[str, Field(min_length=1, max_length=800)],
        confidence: Annotated[float, Field(ge=0, le=1)],
        citations: Annotated[list[Citation], Field(min_length=1, max_length=5)],
        draft_reply: Annotated[str, Field(min_length=1, max_length=1200)],
        runtime: ToolRuntime,
    ) -> str:
        case_id, run_id = _run_ids(runtime)
        rule_set = await self._policies.active_rule_set()
        facts = await self._facts_for(case_id, run_id, rule_set)
        outcome = await self._requests.create(
            RefundProposal(
                case_id=case_id,
                run_id=run_id,
                recommendation=recommendation,
                fee_transaction_ids=fee_transaction_ids,
                summary=summary,
                agent_confidence=confidence,
                citations=citations,
                draft_reply=draft_reply,
            ),
            prepared=(facts, rule_set),
        )
        if outcome.request is None:
            reason = message_for(outcome.rejection_code or "unexpected")
            return f"Rejected: {reason} Correct the proposal once, or call hand_off_to_person."
        self._outcomes.record(
            run_id,
            RunOutcome(status=RunStatus.SUCCEEDED, refund_request_id=outcome.request.id),
        )
        return "Saved. The team member will review your request."

    async def hand_off_to_person(
        self,
        reason_code: HandoffReason,
        note: Annotated[str, Field(max_length=300)],
        runtime: ToolRuntime,
    ) -> str:
        _, run_id = _run_ids(runtime)
        self._outcomes.record(
            run_id,
            RunOutcome(
                status=RunStatus.HANDED_OFF,
                reason_code=f"handoff_{reason_code}",
                note=redact(note.strip()) or None,
            ),
        )
        return "Handed off. A team member will review the case."

    async def _facts(self, runtime: ToolRuntime) -> RefundFacts:
        case_id, run_id = _run_ids(runtime)
        rule_set = await self._policies.active_rule_set()
        return await self._facts_for(case_id, run_id, rule_set)

    async def _facts_for(self, case_id: UUID, run_id: UUID, rule_set: RuleSet) -> RefundFacts:
        cached = self._facts_cache.get(run_id, rule_set.version)
        if cached is not None:
            return cached
        facts = await self._rules.build_facts(case_id, FACTS_ONLY_CONFIDENCE, rule_set)
        self._facts_cache.put(run_id, rule_set.version, facts)
        return facts
