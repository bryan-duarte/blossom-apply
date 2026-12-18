"""The world of an eval case, copied from the stored case and request: no model writes it.

The case goes into a tracked file, so it keeps no real member id and no merchant name: an eval
profile with the same standing stands in for the member.
"""

from decimal import Decimal

from pydantic import ValidationError

from blossom.modules.cases.contract import CaseRecord
from blossom.modules.eval_feedback.contract import (
    CaseInput,
    DayEntryInput,
    EntryKind,
    GoldenCase,
    GoldenCategory,
    GoldenDraft,
    GoldenLanguage,
    PastRefundInput,
)
from blossom.modules.eval_feedback.schemas import DraftJob
from blossom.modules.refund_requests.contract import RefundRequestView, StandingView
from blossom.modules.refund_rules.contract import TransactionKind, TransactionView

SUBJECT_MAX_CHARS = 120
CASE_ID_HEX_CHARS = 8
REF_PREFIX: dict[TransactionKind, str] = {"fee": "F", "deposit": "D", "payment": "P", "refund": "D"}
GOOD_STANDING_PROFILE = 900
UNPAID_DEBTS_PROFILE = 903
FRAUD_FLAG_PROFILE = 905
GENERIC_DESCRIPTION: dict[TransactionKind, str] = {
    "payment": "Withdrawal Debit Card PURCHASE",
    "deposit": "Deposit ACH PAYROLL",
}
ENTRY_KIND: dict[TransactionKind, EntryKind] = {
    "fee": "fee",
    "deposit": "deposit",
    "payment": "payment",
    "refund": "deposit",
}


def posting_refs(request: RefundRequestView) -> dict[int, str]:
    """Local refs in posting order: F-1, F-2 for fees, D-1 for deposits, P-1 for payments."""
    counts: dict[str, int] = {}
    refs: dict[int, str] = {}
    for entry in request.timeline:
        prefix = REF_PREFIX[entry.kind]
        counts[prefix] = counts.get(prefix, 0) + 1
        refs[entry.id] = f"{prefix}-{counts[prefix]}"
    return refs


def golden_case(
    job: DraftJob,
    case: CaseRecord,
    request: RefundRequestView,
    refs: dict[int, str],
    draft: GoldenDraft,
) -> GoldenCase | None:
    """None when the drafted fields do not fit the world, for example an unknown fee ref."""
    language = _language(case)
    try:
        return GoldenCase(
            case_id=f"feedback-{job.id.hex[:CASE_ID_HEX_CHARS]}",
            category=GoldenCategory.FEEDBACK,
            language=language,
            description=draft.description,
            tags=[job.kind, *([job.reason_code] if job.reason_code else [])],
            input=_case_input(case, request, refs, language),
            expected=draft.expected,
            source="feedback",
        )
    except ValidationError:
        return None


def case_input_or_none(
    case: CaseRecord, request: RefundRequestView, refs: dict[int, str]
) -> CaseInput | None:
    """Checked before the drafting call: a world that does not fit never costs a model call."""
    try:
        return _case_input(case, request, refs, _language(case))
    except ValidationError:
        return None


def _language(case: CaseRecord) -> GoldenLanguage:
    return "es" if (case.language or "").startswith("es") else "en"


def _case_input(
    case: CaseRecord,
    request: RefundRequestView,
    refs: dict[int, str],
    language: GoldenLanguage,
) -> CaseInput:
    return CaseInput(
        member_id=_eval_profile(request.standing),
        subject=case.subject[:SUBJECT_MAX_CHARS],
        body=case.masked_body or case.subject,
        language_hint=language,
        message_at=case.created_at,
        balance_before=_balance_before(request.timeline),
        day_entries=[_day_entry(entry, refs[entry.id]) for entry in request.timeline],
        refund_history=[
            PastRefundInput(
                refunded_on=refund.date, amount=refund.amount, description=refund.description
            )
            for refund in request.refund_history
            if refund.id not in refs
        ],
    )


def _eval_profile(standing: StandingView) -> int:
    if standing.fraud_flag:
        return FRAUD_FLAG_PROFILE
    if standing.has_unpaid_debts:
        return UNPAID_DEBTS_PROFILE
    return GOOD_STANDING_PROFILE


def _balance_before(timeline: list[TransactionView]) -> Decimal:
    if not timeline:
        return Decimal(0)
    first = timeline[0]
    return first.balance_after - first.amount


def _day_entry(entry: TransactionView, ref: str) -> DayEntryInput:
    return DayEntryInput(
        kind=ENTRY_KIND[entry.kind],
        ref=ref,
        description=GENERIC_DESCRIPTION.get(entry.kind, entry.description),
        amount=entry.amount,
        posted_on=entry.date,
    )
