from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from blossom.modules.refunds.contract import RefundOrder, ReplyOrder


class RefundOutboxClient(Protocol):
    async def enqueue_refund(self, session: AsyncSession, order: RefundOrder) -> bool: ...

    async def enqueue_reply(self, session: AsyncSession, order: ReplyOrder) -> None: ...


class RefundedFeesClient(Protocol):
    async def fees_already_refunded(self, session: AsyncSession, fee_ids: list[int]) -> bool: ...
