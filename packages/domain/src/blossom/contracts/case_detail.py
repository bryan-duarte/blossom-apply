from blossom.contracts.ai_usage import AiUsageSummary
from blossom.contracts.cases import CaseSummary, ScreeningView
from blossom.contracts.decisions_api import DecisionView
from blossom.contracts.refund_requests import RefundRequestView
from blossom.contracts.runs import RunSummary


class CaseDetail(CaseSummary):
    masked_message: str | None
    language: str | None
    screening: ScreeningView
    attention_reason: str | None
    latest_run: RunSummary | None
    refund_request: RefundRequestView | None
    decisions: list[DecisionView]
    ai_usage: AiUsageSummary
