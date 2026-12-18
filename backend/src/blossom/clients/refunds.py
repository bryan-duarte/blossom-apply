from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from blossom.contracts.refunds import RefundOrder, ReplyOrder


class RefundOutboxClient(Protocol):
    async def enqueue_refund(self, session: AsyncSession, order: RefundOrder) -> None: ...

    async def enqueue_reply(self, session: AsyncSession, order: ReplyOrder) -> None: ...
