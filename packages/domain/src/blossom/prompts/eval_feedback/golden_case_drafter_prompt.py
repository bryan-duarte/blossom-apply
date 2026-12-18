from typing import ClassVar

from pydantic.dataclasses import dataclass

from blossom.modules.eval_feedback.contract import CandidateKind
from blossom.modules.refund_requests.contract import RefundRequestView
from blossom.prompts.prompt_dataclass_base import PromptDataclassBase

SUBMIT_GOLDEN_FIELDS = "submit_golden_fields"


@dataclass(frozen=True, slots=True)
class GoldenCaseDrafterPrompt(PromptDataclassBase):
    """Haiku turns one staff correction into the expected result of an eval case.

    `refs` names each posting of the fee day with the local ref that the case file uses.
    """

    version: ClassVar[int] = 1

    kind: CandidateKind
    reason: str | None
    note: str | None
    eval_note: str | None
    request: RefundRequestView
    refs: dict[int, str]
    final_reply: str
    language: str

    def _get_prompt(self) -> str:
        correction = (
            "The team member rejected the request of the agent."
            if self.kind is CandidateKind.REJECT
            else "The team member approved the request but rewrote the reply."
        )
        postings = "\n".join(
            f"- {self.refs[entry.id]}: {entry.date} {entry.kind} {entry.amount} "
            f"({entry.description})"
            for entry in self.request.timeline
            if entry.id in self.refs
        )
        requested_fees = ", ".join(
            self.refs[fee.id] for fee in self.request.fees if fee.id in self.refs
        )
        standing = self.request.standing
        rule_results = "\n".join(
            f"- {check.check_id}: {check.effect}"
            + (f" ({check.reason_code})" if check.reason_code else "")
            for check in self.request.rule_results
        )
        return f"""<task>
A credit union agent reviews fee refund requests and drafts a reply to the member. A team \
member corrected one of its drafts. Write the expected result of a test case that checks the \
agent does the right thing next time. Call {SUBMIT_GOLDEN_FIELDS} once.
</task>

<correction>
{correction}
Reason: {self.reason or "none given"}
Note of the team member: {self.note or "none"}
What the agent should have done, in the words of the team member: {self.eval_note or "not given"}
</correction>

<agent_request>
Recommendation: {self.request.recommendation}. Amount: {self.request.amount}.
Fees in the request: {requested_fees or "none"}
Summary: {self.request.summary}
Member standing: unpaid debts {standing.has_unpaid_debts}, fraud flag {standing.fraud_flag}, \
refunds in 12 months {standing.refunds_last_12_months}.
Rule results:
{rule_results or "- none"}
Postings of the fee day:
{postings or "- none"}
Draft reply of the agent: {self.request.draft_reply}
</agent_request>

<final_reply>
{self.final_reply}
</final_reply>

<rules>
- expected.case_status lists the statuses that a correct run can end in: awaiting_decision \
when the agent should write a request, manual_review when it should hand the case to a person.
- Use only the refs above in expected.fee_refs.
- expected.recommendation is refund or decline, or leave it out for a hand-off.
- expected.reference_reply is the reply that the member should get, in the language \
"{self.language}". Base it on the final reply when the team member approved it.
- description says in one sentence what the case tests. rationale says why, in two sentences \
or fewer.
- Do not copy names, account numbers or other personal data.
</rules>"""
