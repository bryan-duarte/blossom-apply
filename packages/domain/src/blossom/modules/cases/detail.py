from blossom.modules.ai_usage.contract import AiUsageSummary
from blossom.modules.cases.contract import CaseSummary, ScreeningView
from blossom.modules.decisions.contract import DecisionView
from blossom.modules.investigation.contract import RunSummary
from blossom.modules.refund_requests.contract import RefundRequestView


class CaseDetail(CaseSummary):
    masked_message: str | None
    language: str | None
    screening: ScreeningView
    attention_reason: str | None
    latest_run: RunSummary | None
    refund_request: RefundRequestView | None
    decisions: list[DecisionView]
    ai_usage: AiUsageSummary
