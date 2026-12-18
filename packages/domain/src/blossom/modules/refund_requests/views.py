from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from blossom.modules.policies.client import PoliciesClient
from blossom.modules.refund_requests.contract import (
    LockedRequest,
    Recommendation,
    RefundRequestView,
    RequestStatus,
)
from blossom.modules.refund_requests.repository import RefundRequestsRepository


class RefundRequestViews:
    def __init__(self, repository: RefundRequestsRepository, policies: PoliciesClient) -> None:
        self._repository = repository
        self._policies = policies

    async def view(self, case_id: UUID) -> RefundRequestView | None:
        request_id = await self._repository.latest_id_for_case(case_id)
        return await self.view_by_id(request_id) if request_id else None

    async def view_by_id(self, request_id: UUID) -> RefundRequestView | None:
        active_rule_set = await self._policies.active_rule_set()
        view = await self._repository.view(request_id, active_rule_set.version)
        if view is None:
            return None
        # A lower limit in the active rules also applies to a request made before it.
        over_limit = (
            view.recommendation is Recommendation.REFUND
            and view.amount > active_rule_set.values.luis_approval_limit
        )
        if over_limit and not view.requires_supervisor:
            return view.model_copy(update={"requires_supervisor": True})
        return view

    async def open_amounts(self, case_ids: list[UUID]) -> dict[UUID, Decimal]:
        if not case_ids:
            return {}
        return await self._repository.open_amounts(case_ids)

    async def lock_latest(self, session: AsyncSession, case_id: UUID) -> LockedRequest | None:
        return await self._repository.lock_latest(session, case_id)

    async def set_status(
        self,
        session: AsyncSession,
        request_id: UUID,
        expected_version: int,
        status: RequestStatus,
        final_reply: str,
    ) -> bool:
        return await self._repository.set_status(
            session, request_id, expected_version, status, final_reply
        )
