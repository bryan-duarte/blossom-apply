import asyncio
from datetime import timedelta
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import func, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from blossom.core.logging import get_logger
from blossom.core.messages import message_for
from blossom.modules.investigation.contract import (
    ACTIVE_RUN_STATUSES,
    RunKind,
    RunOutcome,
    RunRecord,
    RunStatus,
    RunSummary,
)
from blossom.modules.investigation.models import AgentRun

LEASE = timedelta(seconds=60)
HEARTBEAT_S = 15
FOLLOW_UP_HISTORY_LIMIT = 50
logger = get_logger(__name__)
ACTIVE_STATUS_VALUES = [status.value for status in ACTIVE_RUN_STATUSES]
# Literal values, not bound parameters: with bound parameters, Postgres cannot match the
# partial unique index once it switches the prepared statement to a generic plan.
ACTIVE_RUN_PREDICATE = text(
    "status IN (" + ", ".join(f"'{value}'" for value in sorted(ACTIVE_STATUS_VALUES)) + ")"
)


def _thread_for(case_id: UUID, kind: RunKind, run_id: UUID) -> Any:
    """An investigation starts a fresh thread, so a re-run calls the tools again instead of
    reusing old results. A follow-up continues the thread of the latest investigation."""
    if kind is RunKind.INVESTIGATION:
        return run_id
    latest_investigation_thread = (
        select(AgentRun.thread_id)
        .where(AgentRun.case_id == case_id, AgentRun.kind == RunKind.INVESTIGATION)
        .order_by(AgentRun.created_at.desc())
        .limit(1)
        .scalar_subquery()
    )
    return func.coalesce(latest_investigation_thread, run_id)


def _record(row: AgentRun) -> RunRecord:
    return RunRecord.model_validate(row, from_attributes=True)


def summary_of(run: RunRecord) -> RunSummary:
    return RunSummary(
        id=run.id,
        kind=run.kind,
        status=run.status,
        is_active=run.status in ACTIVE_RUN_STATUSES,
        question=run.question,
        outcome_reason=message_for(run.outcome_reason_code) if run.outcome_reason_code else None,
        outcome_note=run.outcome_note,
        started_at=run.created_at,
        finished_at=run.finished_at,
    )


class RunsRepository:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def create(
        self,
        session: AsyncSession,
        case_id: UUID,
        kind: RunKind,
        actor_id: str,
        question: str | None,
    ) -> RunRecord | None:
        run_id = uuid4()
        row = await session.scalar(
            insert(AgentRun)
            .values(
                id=run_id,
                case_id=case_id,
                thread_id=_thread_for(case_id, kind, run_id),
                kind=kind,
                status=RunStatus.QUEUED,
                actor_id=actor_id,
                question=question,
                lease_expires_at=func.now() + LEASE,
            )
            .on_conflict_do_nothing(
                index_elements=["case_id"],
                index_where=ACTIVE_RUN_PREDICATE,
            )
            .returning(AgentRun)
        )
        return _record(row) if row else None

    async def active_run_id(self, case_id: UUID) -> UUID | None:
        async with self._sessions() as session:
            return await session.scalar(
                select(AgentRun.id).where(
                    AgentRun.case_id == case_id, AgentRun.status.in_(ACTIVE_STATUS_VALUES)
                )
            )

    async def mark_running(self, run_id: UUID) -> None:
        await self._update(run_id, status=RunStatus.RUNNING, lease_expires_at=func.now() + LEASE)

    async def keep_alive(self, run_id: UUID) -> None:
        while True:
            await asyncio.sleep(HEARTBEAT_S)
            try:
                await self._update(run_id, lease_expires_at=func.now() + LEASE)
            except Exception:
                logger.exception("heartbeat_failed", extra={"run_id": str(run_id)})

    async def finish(self, session: AsyncSession, run_id: UUID, outcome: RunOutcome) -> bool:
        finished = await session.scalar(
            update(AgentRun)
            .where(AgentRun.id == run_id, AgentRun.status.in_(ACTIVE_STATUS_VALUES))
            .values(
                status=outcome.status,
                outcome_reason_code=outcome.reason_code,
                outcome_note=outcome.note,
                finished_at=func.now(),
            )
            .returning(AgentRun.id)
        )
        return finished is not None

    async def fail_expired(self, reason_code: str) -> list[RunRecord]:
        async with self._sessions.begin() as session:
            rows = await session.scalars(
                update(AgentRun)
                .where(
                    AgentRun.status.in_(ACTIVE_STATUS_VALUES),
                    AgentRun.lease_expires_at < func.now(),
                )
                .values(
                    status=RunStatus.FAILED,
                    outcome_reason_code=reason_code,
                    finished_at=func.now(),
                )
                .returning(AgentRun)
            )
            return [_record(row) for row in rows]

    async def find(self, run_id: UUID) -> RunRecord | None:
        async with self._sessions() as session:
            row = await session.get(AgentRun, run_id)
            return _record(row) if row else None

    async def latest_for_case(
        self, case_id: UUID, kind: RunKind | None = None
    ) -> RunSummary | None:
        query = select(AgentRun).where(AgentRun.case_id == case_id)
        if kind is not None:
            query = query.where(AgentRun.kind == kind)
        async with self._sessions() as session:
            row = await session.scalar(query.order_by(AgentRun.created_at.desc()).limit(1))
        return summary_of(_record(row)) if row else None

    async def _update(self, run_id: UUID, **values: object) -> None:
        async with self._sessions.begin() as session:
            await session.execute(
                update(AgentRun)
                .where(AgentRun.id == run_id, AgentRun.status.in_(ACTIVE_STATUS_VALUES))
                .values(**values)
            )

    async def follow_ups(self, case_id: UUID) -> list[RunRecord]:
        async with self._sessions() as session:
            rows = await session.scalars(
                select(AgentRun)
                .where(AgentRun.case_id == case_id, AgentRun.kind == RunKind.FOLLOW_UP)
                .order_by(AgentRun.created_at.desc())
                .limit(FOLLOW_UP_HISTORY_LIMIT)
            )
            return [_record(row) for row in reversed(list(rows))]
