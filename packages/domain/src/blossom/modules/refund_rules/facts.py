from datetime import timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from blossom.modules.cases.client import CasesClient
from blossom.modules.members.client import MembersClient
from blossom.modules.policies.contract import RuleValues
from blossom.modules.refund_rules import queries
from blossom.modules.refund_rules.contract import RefundFacts, TransactionView
from blossom.modules.refund_rules.errors import CaseNotReadyForFacts

FEE_LOOKBACK_DAYS = 30
REFUND_HISTORY_DAYS = 365


def _payments_that_overdrew(timeline: list[TransactionView]) -> list[TransactionView]:
    last_fee_ref = max(entry.posting_ref for entry in timeline if entry.kind == "fee")
    return [
        entry for entry in timeline if entry.kind == "payment" and entry.posting_ref < last_fee_ref
    ]


def _balance_before(entries: list[TransactionView], fallback: Decimal) -> Decimal:
    if not entries:
        return fallback
    first = entries[0]
    return first.balance_after - first.amount


class RefundFactsBuilder:
    def __init__(
        self,
        sessions: async_sessionmaker[AsyncSession],
        cases: CasesClient,
        members: MembersClient,
    ) -> None:
        self._sessions = sessions
        self._cases = cases
        self._members = members

    async def build(self, case_id: UUID, agent_confidence: float, rules: RuleValues) -> RefundFacts:
        case = await self._cases.find(case_id)
        if case is None:
            raise CaseNotReadyForFacts()
        profile = await self._members.profile(case.member_id)
        patterns = rules.refundable_fee_descriptions
        async with self._sessions() as session:
            asked_on = await queries.message_date(session, case.conversation_id)
            if asked_on is None:
                raise CaseNotReadyForFacts()
            chosen = await queries.chosen_fee(session, case.conversation_id, patterns)
            first_day = chosen.date if chosen else asked_on - timedelta(days=FEE_LOOKBACK_DAYS)
            last_day = chosen.date if chosen else asked_on
            candidates = await queries.fee_candidates(
                session, case.member_id, first_day, last_day, patterns
            )
            fee_day = candidates[-1].date if candidates else None
            fees = [fee for fee in candidates if fee.date == fee_day]
            # The fee the member chose sets the sub-account; other sub-accounts' fees are not it.
            fee_sub_account = (
                chosen.sub_account_id if chosen else (fees[0].sub_account_id if fees else None)
            )
            fees = [fee for fee in fees if fee.sub_account_id == fee_sub_account]
            timeline: list[TransactionView] = []
            deposits = Decimal("0")
            if fee_day is not None and fee_sub_account is not None:
                timeline = await queries.day_timeline(session, fee_sub_account, fee_day, patterns)
                deposits = await queries.deposits_total(
                    session,
                    fee_sub_account,
                    fee_day,
                    fee_day + timedelta(days=rules.same_day_deposit_window_days),
                )
            history_end = fee_day or asked_on
            history = await queries.refund_history(
                session,
                case.member_id,
                history_end - timedelta(days=REFUND_HISTORY_DAYS),
                history_end,
                patterns,
            )
        payments = _payments_that_overdrew(timeline) if fees else []
        return RefundFacts(
            member_id=case.member_id,
            message_date=asked_on,
            fee_day=fee_day,
            fees=fees,
            fee_days_in_window=len({candidate.date for candidate in candidates}),
            day_timeline=timeline,
            payments_before_fee_total=sum((-entry.amount for entry in payments), Decimal("0")),
            balance_before_payments=_balance_before(payments, _balance_before(fees, Decimal("0"))),
            same_day_deposits_total=deposits,
            refund_history=history,
            unpaid_debts=profile.unpaid_debts,
            fraud_flag=profile.fraud_flag,
            risk_level=case.risk_level,
            agent_confidence=agent_confidence,
        )
