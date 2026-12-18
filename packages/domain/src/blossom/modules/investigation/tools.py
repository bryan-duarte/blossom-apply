from typing import Annotated, Any
from uuid import UUID

from langchain.tools import ToolRuntime
from langchain_core.tools import BaseTool, StructuredTool
from pydantic import BaseModel, Field

from blossom.clients.cases import CasesClient
from blossom.clients.members import MembersClient
from blossom.clients.policies import PoliciesClient
from blossom.clients.refund_requests import RefundRequestsClient
from blossom.clients.refund_rules import RefundRulesClient
from blossom.contracts.refund_requests import Citation, Recommendation, RefundProposal
from blossom.contracts.refund_rules import RefundFacts
from blossom.contracts.runs import RunOutcome, RunStatus
from blossom.core.logging import get_logger
from blossom.core.messages import message_for
from blossom.modules.investigation.outcomes import RunOutcomes
from blossom.modules.investigation.schemas import (
    CaseForAgent,
    DayEntry,
    FeeDay,
    HandoffReason,
    MemberStanding,
    PastRefund,
)

DEFAULT_SEARCH_RESULTS = 5
MAX_SEARCH_RESULTS = 8
FACTS_ONLY_CONFIDENCE = 0.0
TOOL_UNAVAILABLE = (
    "This information is not available right now. Call hand_off_to_person with "
    "reason tool_unavailable."
)

logger = get_logger(__name__)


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
    ) -> None:
        self._cases = cases
        self._rules = rules
        self._policies = policies
        self._members = members
        self._requests = requests
        self._outcomes = outcomes

    def main_tools(self) -> list[BaseTool]:
        return [
            self._tool(self.get_case, "Read the masked member message, topic and language."),
            self._tool(
                self.list_fee_day_transactions,
                "Find the fee the member chose, or else the latest fee in the 30 days before "
                "the message, and list that day's transactions in posting order.",
            ),
            self._tool(self.get_refund_history, "List the fee refunds of the last 12 months."),
            self._tool(
                self.get_member_standing, "Check unpaid debts and fraud flag of the member."
            ),
            self._tool(self.get_refund_rules, "Read the active refund rules and their version."),
            self._tool(
                self.create_refund_request,
                "Save your refund or decline request for the team member. Use it once.",
            ),
            self._tool(
                self.hand_off_to_person,
                "Send the case to a team member without a request when you cannot decide.",
            ),
        ]

    def policy_tools(self) -> list[BaseTool]:
        return [
            self._tool(self.search_policies, "Search the credit union policy documents for a rule.")
        ]

    @staticmethod
    def _tool(function: Any, description: str) -> BaseTool:
        return StructuredTool.from_function(
            coroutine=function, name=function.__name__, description=description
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
        if facts is None:
            return TOOL_UNAVAILABLE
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
        if facts is None:
            return TOOL_UNAVAILABLE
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
        try:
            profile = await self._members.profile(case.member_id) if case else None
        except Exception:
            logger.exception("tool_failed", extra={"tool": "get_member_standing"})
            profile = None
        if profile is None:
            return TOOL_UNAVAILABLE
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
        return _json(hits)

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
            )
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
            run_id, RunOutcome(status=RunStatus.HANDED_OFF, reason_code=f"handoff_{reason_code}")
        )
        return "Handed off. A team member will review the case."

    async def _facts(self, runtime: ToolRuntime) -> RefundFacts | None:
        case_id, _ = _run_ids(runtime)
        try:
            rule_set = await self._policies.active_rule_set()
            return await self._rules.build_facts(case_id, FACTS_ONLY_CONFIDENCE, rule_set)
        except Exception:
            logger.exception("tool_failed", extra={"tool": "facts"})
            return None
