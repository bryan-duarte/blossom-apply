import asyncio
import time
from uuid import UUID

from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from blossom.container import Container, build_container
from blossom.core.logging import get_logger
from blossom.core.observability import elapsed_ms
from blossom.core.settings import EvalSettings, Settings
from blossom.evals.errors import CaseRunError
from blossom.evals.fixtures import insert_fixture
from blossom.evals.schemas import InsertedFixture, Observation
from blossom.modules.ai_usage.contract import AiUsageSummary
from blossom.modules.cases.contract import CaseStatus
from blossom.modules.cases.detail import CaseDetail
from blossom.modules.eval_feedback.contract import GoldenCase
from blossom.modules.investigation.contract import ACTIVE_RUN_STATUSES
from blossom.modules.run_events.contract import RunEventType

EVAL_ANALYST_ID = "S14"
ASYNC_DRIVER = "postgresql+asyncpg"
POLL_INTERVAL_S = 2.0
CASE_TIMEOUT_MARGIN_S = 60.0
IN_FLIGHT_STATUSES = frozenset({CaseStatus.SCREENING, CaseStatus.READY, CaseStatus.INVESTIGATING})

logger = get_logger(__name__)


def eval_core_admin_url(evals: EvalSettings, settings: Settings) -> str:
    core_database = make_url(str(settings.db.core_url)).database
    admin_url = make_url(str(evals.admin_url)).set(drivername=ASYNC_DRIVER, database=core_database)
    return admin_url.render_as_string(hide_password=False)


class CaseRunner:
    """Runs golden cases through the real intake pipeline of one container."""

    def __init__(self, container: Container, admin_engine: AsyncEngine, run_timeout_s: float):
        self._container = container
        self._admin_engine = admin_engine
        self._case_timeout_s = run_timeout_s + CASE_TIMEOUT_MARGIN_S

    async def observe(self, case: GoldenCase, case_number: int) -> Observation:
        started_at = time.monotonic()
        fixture: InsertedFixture | None = None
        try:
            async with asyncio.timeout(self._case_timeout_s):
                fixture = await insert_fixture(self._admin_engine, case.input, case_number)
                return await self._run(case, fixture, started_at)
        except TimeoutError:
            error_code = "case_timed_out"
        except CaseRunError as exc:
            error_code = exc.code
        except Exception:
            logger.exception("eval_case_crashed", extra={"case_id": case.case_id})
            error_code = "case_crashed"
        return Observation(
            case_id=case.case_id,
            detail=None,
            follow_up_answer=None,
            tools=[],
            usage=AiUsageSummary.empty(),
            latency_ms=elapsed_ms(started_at),
            transaction_ids=fixture.transaction_ids if fixture else {},
            error_code=error_code,
        )

    async def _run(
        self, case: GoldenCase, fixture: InsertedFixture, started_at: float
    ) -> Observation:
        await self._container.intake.process(fixture.conversation_id)
        case_record = await self._container.cases.find_by_conversation(fixture.conversation_id)
        if case_record is None:
            raise CaseRunError("case_not_opened")
        detail = await self._settled_detail(case_record.id)
        tools = await self._tools_called(detail)
        follow_up_answer = None
        if case.follow_up_question:
            follow_up_answer = await self._ask(detail.id, case.follow_up_question)
            detail = await self._container.cases.detail(detail.id)
        return Observation(
            case_id=case.case_id,
            detail=detail,
            follow_up_answer=follow_up_answer,
            tools=tools,
            usage=detail.ai_usage,
            latency_ms=elapsed_ms(started_at),
            transaction_ids=fixture.transaction_ids,
        )

    async def _settled_detail(self, case_id: UUID) -> CaseDetail:
        while True:
            detail = await self._container.cases.detail(case_id)
            run_is_active = detail.latest_run is not None and detail.latest_run.is_active
            if detail.status not in IN_FLIGHT_STATUSES and not run_is_active:
                return detail
            await asyncio.sleep(POLL_INTERVAL_S)

    async def _tools_called(self, detail: CaseDetail) -> list[str]:
        if detail.latest_run is None:
            return []
        events = await self._container.run_events.history(detail.latest_run.id)
        return [
            str(event.payload.get("tool"))
            for event in events
            if event.type is RunEventType.TOOL_CALLED
        ]

    async def _ask(self, case_id: UUID, question: str) -> str | None:
        accepted = await self._container.investigation.send_message(
            case_id, question, EVAL_ANALYST_ID
        )
        while True:
            exchanges = await self._container.investigation.exchanges(case_id)
            asked = next((item for item in exchanges if item.run_id == accepted.run_id), None)
            if asked is not None and asked.status not in ACTIVE_RUN_STATUSES:
                return asked.answer
            await asyncio.sleep(POLL_INTERVAL_S)


async def observe_dataset(
    settings: Settings, cases: list[GoldenCase], concurrency: int
) -> list[Observation]:
    """Each case gets the number of its place in the list, so its fixture member is its own."""
    admin_engine = create_async_engine(eval_core_admin_url(EvalSettings(), settings))
    container = await build_container(settings)
    runner = CaseRunner(container, admin_engine, settings.agent.run_timeout_s)
    slots = asyncio.Semaphore(concurrency)
    try:
        return list(
            await asyncio.gather(
                *(
                    _observe_in_slot(runner, slots, case, case_number)
                    for case_number, case in enumerate(cases, start=1)
                )
            )
        )
    finally:
        await container.close()
        await admin_engine.dispose()


async def _observe_in_slot(
    runner: CaseRunner, slots: asyncio.Semaphore, case: GoldenCase, case_number: int
) -> Observation:
    async with slots:
        observation = await runner.observe(case, case_number)
    logger.info(
        "eval_case_observed",
        extra={"case_id": case.case_id, "error_code": observation.error_code},
    )
    return observation
