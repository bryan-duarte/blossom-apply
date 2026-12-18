import asyncio
from uuid import UUID

from blossom.clients.cases import CasesClient
from blossom.contracts.cases import CaseStatus
from blossom.contracts.runs import RunAccepted, RunKind, RunRecord
from blossom.core.db.engines import UnitOfWork
from blossom.core.errors import Conflict
from blossom.core.logging import get_logger
from blossom.modules.investigation.errors import RunAlreadyActive
from blossom.modules.investigation.prompts import INVESTIGATION_REQUEST
from blossom.modules.investigation.runner import AgentRunner
from blossom.modules.investigation.runs import RunsRepository

RUN_INTERRUPTED = "run_interrupted"

logger = get_logger(__name__)


class InvestigationService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        runs: RunsRepository,
        cases: CasesClient,
        runner: AgentRunner,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._runs = runs
        self._cases = cases
        self._runner = runner
        self._active_tasks: set[asyncio.Task[None]] = set()

    async def start_run(self, case_id: UUID, actor_id: str) -> RunAccepted:
        run = await self._open_run(case_id, RunKind.INVESTIGATION, actor_id, question=None)
        self._launch(run, INVESTIGATION_REQUEST)
        return RunAccepted(run_id=run.id, status=run.status)

    def _launch(self, run: RunRecord, prompt: str) -> None:
        task = asyncio.create_task(self._runner.run(run, prompt))
        self._active_tasks.add(task)
        task.add_done_callback(self._active_tasks.discard)

    async def reap_stale_runs(self) -> None:
        for run in await self._runs.fail_expired(RUN_INTERRUPTED):
            logger.warning("run_interrupted", extra={"run_id": str(run.id)})
            try:
                async with self._unit_of_work.transaction() as session:
                    await self._cases.move(
                        session, run.case_id, CaseStatus.MANUAL_REVIEW, RUN_INTERRUPTED
                    )
            except Conflict:
                logger.warning("case_not_moved_after_interrupt", extra={"run_id": str(run.id)})

    async def _open_run(
        self, case_id: UUID, kind: RunKind, actor_id: str, question: str | None
    ) -> RunRecord:
        async with self._unit_of_work.transaction() as session:
            run = await self._runs.create(session, case_id, kind, actor_id, question)
            if run is None:
                raise RunAlreadyActive(await self._runs.active_run_id(case_id))
            await self._cases.move(session, case_id, CaseStatus.INVESTIGATING)
        logger.info("run_queued", extra={"run_id": str(run.id), "kind": kind})
        return run
