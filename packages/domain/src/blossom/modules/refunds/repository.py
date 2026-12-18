from datetime import timedelta
from uuid import UUID, uuid4

from sqlalchemy import delete, func, insert, or_, select, update
from sqlalchemy.dialects.postgresql import insert as upsert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from blossom.modules.refunds.contract import (
    OutboxStatus,
    RefundJob,
    RefundOrder,
    ReplyJob,
    ReplyOrder,
)
from blossom.modules.refunds.models import MemberReply, RefundedFee, RefundOutbox

LEASE = timedelta(seconds=60)


def _refund_job(row: RefundOutbox) -> RefundJob:
    return RefundJob.model_validate(row, from_attributes=True)


def _reply_job(row: MemberReply) -> ReplyJob:
    return ReplyJob.model_validate(row, from_attributes=True)


class RefundsRepository:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def enqueue_refund(self, session: AsyncSession, order: RefundOrder) -> bool:
        """Queue the refund and claim its fees. False when another refund holds one of them."""
        refund_id = uuid4()
        await session.execute(
            insert(RefundOutbox).values(
                id=refund_id,
                idem_key=uuid4(),
                status=OutboxStatus.PENDING,
                **order.model_dump(exclude={"fee_transaction_ids"}),
            )
        )
        claimed = await session.scalars(
            upsert(RefundedFee)
            .values(
                [
                    {"transaction_id": fee_id, "refund_id": refund_id}
                    for fee_id in order.fee_transaction_ids
                ]
            )
            .on_conflict_do_nothing(index_elements=[RefundedFee.transaction_id])
            .returning(RefundedFee.transaction_id)
        )
        return len(set(claimed)) == len(set(order.fee_transaction_ids))

    async def fees_already_refunded(self, session: AsyncSession, fee_ids: list[int]) -> bool:
        claimed_id = await session.scalar(
            select(RefundedFee.transaction_id)
            .where(RefundedFee.transaction_id.in_(fee_ids))
            .limit(1)
        )
        return claimed_id is not None

    async def enqueue_reply(self, session: AsyncSession, order: ReplyOrder) -> None:
        await session.execute(
            insert(MemberReply).values(
                id=uuid4(), status=OutboxStatus.PENDING, **order.model_dump()
            )
        )

    async def claim_due_refunds(self, limit: int) -> list[RefundJob]:
        lease_expired = (RefundOutbox.status == OutboxStatus.PROCESSING) & (
            RefundOutbox.lease_expires_at < func.now()
        )
        due = (RefundOutbox.status == OutboxStatus.PENDING) & (
            RefundOutbox.next_attempt_at <= func.now()
        )
        async with self._sessions.begin() as session:
            claimable = (
                select(RefundOutbox.id)
                .where(or_(due, lease_expired))
                .order_by(RefundOutbox.next_attempt_at)
                .limit(limit)
                .with_for_update(skip_locked=True)
            )
            rows = await session.scalars(
                update(RefundOutbox)
                .where(RefundOutbox.id.in_(claimable.scalar_subquery()))
                .values(
                    status=OutboxStatus.PROCESSING,
                    lease_expires_at=func.now() + LEASE,
                    updated_at=func.now(),
                )
                .returning(RefundOutbox)
            )
            return [_refund_job(row) for row in rows]

    async def expired_refund_leases(self) -> list[RefundJob]:
        async with self._sessions() as session:
            rows = await session.scalars(
                select(RefundOutbox).where(
                    RefundOutbox.status == OutboxStatus.PROCESSING,
                    RefundOutbox.lease_expires_at < func.now(),
                )
            )
            return [_refund_job(row) for row in rows]

    async def mark_refund_succeeded(
        self, session: AsyncSession, refund_id: UUID, transaction_id: int
    ) -> bool:
        updated_id = await session.scalar(
            update(RefundOutbox)
            .where(RefundOutbox.id == refund_id, RefundOutbox.status == OutboxStatus.PROCESSING)
            .values(
                status=OutboxStatus.SUCCEEDED,
                provider_transaction_id=transaction_id,
                lease_expires_at=None,
                updated_at=func.now(),
            )
            .returning(RefundOutbox.id)
        )
        return updated_id is not None

    async def schedule_retry(
        self, refund_id: UUID, attempts: int, delay: timedelta, error_code: str
    ) -> None:
        await self._update_refund(
            refund_id,
            status=OutboxStatus.PENDING,
            attempts=attempts,
            next_attempt_at=func.now() + delay,
            lease_expires_at=None,
            last_error_code=error_code,
        )

    async def mark_refund_failed(
        self, session: AsyncSession, refund_id: UUID, attempts: int, error_code: str
    ) -> bool:
        updated_id = await session.scalar(
            update(RefundOutbox)
            .where(RefundOutbox.id == refund_id, RefundOutbox.status == OutboxStatus.PROCESSING)
            .values(
                status=OutboxStatus.FAILED,
                attempts=attempts,
                last_error_code=error_code,
                lease_expires_at=None,
                updated_at=func.now(),
            )
            .returning(RefundOutbox.id)
        )
        if updated_id is None:
            return False
        await session.execute(delete(RefundedFee).where(RefundedFee.refund_id == refund_id))
        return True

    async def release_refund(self, refund_id: UUID) -> None:
        await self._update_refund(refund_id, status=OutboxStatus.PENDING, lease_expires_at=None)

    async def claim_due_replies(self, limit: int) -> list[ReplyJob]:
        """Claim due replies and replies whose worker stopped before it finished (lease expired)."""
        lease_expired = (MemberReply.status == OutboxStatus.PROCESSING) & (
            MemberReply.lease_expires_at < func.now()
        )
        due = (MemberReply.status == OutboxStatus.PENDING) & (
            MemberReply.next_attempt_at <= func.now()
        )
        async with self._sessions.begin() as session:
            claimable = (
                select(MemberReply.id)
                .where(or_(due, lease_expired))
                .order_by(MemberReply.next_attempt_at)
                .limit(limit)
                .with_for_update(skip_locked=True)
            )
            rows = await session.scalars(
                update(MemberReply)
                .where(MemberReply.id.in_(claimable.scalar_subquery()))
                .values(
                    status=OutboxStatus.PROCESSING,
                    attempts=MemberReply.attempts + 1,
                    lease_expires_at=func.now() + LEASE,
                )
                .returning(MemberReply)
            )
            return [_reply_job(row) for row in rows]

    async def finish_reply(self, reply_id: UUID, status: OutboxStatus) -> None:
        async with self._sessions.begin() as session:
            sent_at = func.now() if status is OutboxStatus.SUCCEEDED else None
            await session.execute(
                update(MemberReply)
                .where(MemberReply.id == reply_id)
                .values(status=status, sent_at=sent_at, lease_expires_at=None)
            )

    async def retry_reply(self, reply_id: UUID, delay: timedelta) -> None:
        async with self._sessions.begin() as session:
            await session.execute(
                update(MemberReply)
                .where(MemberReply.id == reply_id)
                .values(
                    status=OutboxStatus.PENDING,
                    next_attempt_at=func.now() + delay,
                    lease_expires_at=None,
                )
            )

    async def _update_refund(self, refund_id: UUID, **values: object) -> None:
        async with self._sessions.begin() as session:
            await session.execute(
                update(RefundOutbox)
                .where(RefundOutbox.id == refund_id, RefundOutbox.status == OutboxStatus.PROCESSING)
                .values(updated_at=func.now(), **values)
            )
