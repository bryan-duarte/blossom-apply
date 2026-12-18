import asyncio
from datetime import timedelta

from pydantic import ValidationError

from blossom.core.actor import SYSTEM_ACTOR
from blossom.core.db.engines import UnitOfWork
from blossom.core.errors import RejectedByDependency
from blossom.core.logging import get_logger
from blossom.modules.audit.client import AuditClient
from blossom.modules.audit.contract import AuditEntry
from blossom.modules.cases.client import CasesClient
from blossom.modules.cases.contract import CaseStatus
from blossom.modules.conversations.client import ConversationsClient
from blossom.modules.members.client import MembersClient
from blossom.modules.members.contract import RefundCommand, RefundReceipt
from blossom.modules.refunds.contract import OutboxStatus, RefundJob, ReplyJob, ReplyOrder
from blossom.modules.refunds.repository import RefundsRepository

BATCH_SIZE = 10
MAX_ATTEMPTS = 8
MAX_BACKOFF_S = 300
REFUND_DESCRIPTION = "Deposit Fee Refund Courtesy Pay Fee"
REFUND_FAILED = "refund_could_not_be_sent"

logger = get_logger(__name__)


def backoff(attempts: int) -> timedelta:
    return timedelta(seconds=min(2**attempts, MAX_BACKOFF_S))


def as_command(job: RefundJob) -> RefundCommand:
    return RefundCommand(
        idem_key=job.idem_key,
        sub_account_id=job.sub_account_id,
        amount=job.amount,
        description=REFUND_DESCRIPTION,
    )


class RefundDispatcher:
    def __init__(
        self,
        repository: RefundsRepository,
        unit_of_work: UnitOfWork,
        members: MembersClient,
        cases: CasesClient,
        conversations: ConversationsClient,
        audit: AuditClient,
    ) -> None:
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._members = members
        self._cases = cases
        self._conversations = conversations
        self._audit = audit

    async def cycle(self) -> int:
        refunds = await self._repository.claim_due_refunds(BATCH_SIZE)
        await asyncio.gather(*(self._dispatch_refund(job) for job in refunds))
        replies = await self._repository.claim_due_replies(BATCH_SIZE)
        await asyncio.gather(*(self._send_reply(job) for job in replies))
        return len(refunds) + len(replies)

    async def _dispatch_refund(self, job: RefundJob) -> None:
        try:
            receipt = await asyncio.shield(self._members.execute_refund(as_command(job)))
        except (ValidationError, RejectedByDependency) as exc:
            # A retry sends the same refund, so it fails the same way: stop now.
            await self._fail(job, job.attempts + 1, type(exc).__name__)
            return
        except Exception as exc:
            await self._retry_or_fail(job, type(exc).__name__)
            return
        await self._record_success(job, receipt)

    async def _retry_or_fail(self, job: RefundJob, error_code: str) -> None:
        attempts = job.attempts + 1
        logger.warning(
            "refund_attempt_failed",
            extra={"refund_id": str(job.id), "attempts": attempts, "error": error_code},
        )
        if attempts < MAX_ATTEMPTS:
            await self._repository.schedule_retry(job.id, attempts, backoff(attempts), error_code)
            return
        await self._fail(job, attempts, error_code)

    async def _fail(self, job: RefundJob, attempts: int, error_code: str) -> None:
        if await self._refund_already_posted(job):
            return
        async with self._unit_of_work.transaction() as session:
            if not await self._repository.mark_refund_failed(session, job.id, attempts, error_code):
                return
            await self._cases.move(session, job.case_id, CaseStatus.MANUAL_REVIEW, REFUND_FAILED)
            await self._audit.record(
                session,
                AuditEntry(
                    actor=SYSTEM_ACTOR,
                    action="refund.failed",
                    entity_type="case",
                    entity_id=str(job.case_id),
                    reason_code=REFUND_FAILED,
                ),
            )

    async def _refund_already_posted(self, job: RefundJob) -> bool:
        try:
            receipt = await self._members.find_refund(job.idem_key)
        except Exception:
            logger.exception("refund_lookup_failed", extra={"refund_id": str(job.id)})
            await self._repository.schedule_retry(
                job.id, job.attempts, backoff(MAX_ATTEMPTS), "refund_lookup_failed"
            )
            return True
        if receipt is None:
            return False
        await self._record_success(job, receipt)
        return True

    async def _record_success(self, job: RefundJob, receipt: RefundReceipt) -> None:
        async with self._unit_of_work.transaction() as session:
            if not await self._repository.mark_refund_succeeded(
                session, job.id, receipt.transaction_id
            ):
                return
            case = await self._cases.move(session, job.case_id, CaseStatus.RESOLVED)
            await self._repository.enqueue_reply(
                session,
                ReplyOrder(
                    case_id=job.case_id,
                    conversation_id=case.conversation_id,
                    author_id=SYSTEM_ACTOR.id,
                    body=job.final_reply,
                ),
            )
            await self._audit.record(
                session,
                AuditEntry(
                    actor=SYSTEM_ACTOR,
                    action="refund.succeeded",
                    entity_type="case",
                    entity_id=str(job.case_id),
                    data={"transaction_id": receipt.transaction_id, "amount": str(job.amount)},
                ),
            )
        logger.info("refund_sent", extra={"refund_id": str(job.id)})

    async def _send_reply(self, job: ReplyJob) -> None:
        try:
            await self._conversations.reply(job.conversation_id, job.author_id, job.body, job.id)
        except Exception:
            logger.exception("reply_failed", extra={"reply_id": str(job.id)})
            if job.attempts >= MAX_ATTEMPTS:
                await self._repository.finish_reply(job.id, OutboxStatus.FAILED)
                logger.error("reply_gave_up", extra={"reply_id": str(job.id)})
            else:
                await self._repository.retry_reply(job.id, backoff(job.attempts))
            return
        await self._repository.finish_reply(job.id, OutboxStatus.SUCCEEDED)

    async def reconcile(self) -> None:
        for job in await self._repository.expired_refund_leases():
            try:
                receipt = await self._members.find_refund(job.idem_key)
            except Exception:
                logger.exception("reconcile_lookup_failed", extra={"refund_id": str(job.id)})
                continue
            if receipt is None:
                await self._repository.release_refund(job.id)
                continue
            try:
                await self._record_success(job, receipt)
            except Exception:
                logger.exception("reconcile_record_failed", extra={"refund_id": str(job.id)})
        logger.info("refunds_reconciled")
