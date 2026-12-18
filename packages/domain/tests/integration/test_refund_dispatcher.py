from collections.abc import AsyncIterator
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import UUID

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine

from blossom.container import WorkerContainer, build_worker_container
from blossom.core.settings import WorkerSettings
from blossom.modules.cases.models import Case
from blossom_testkit.cases import seed_approved_refund
from blossom_testkit.environment import TEST_DATABASES, ContainerEnvironment
from blossom_testkit.ledger import Ledger, Posting

pytestmark = pytest.mark.anyio

SMALL_FEE = Decimal("35.00")
FEE_DAY = date(2026, 12, 14)
MESSAGE_SENT_AT = datetime(2026, 12, 14, 18, 30, tzinfo=UTC)


@pytest.fixture
async def worker(
    test_databases: ContainerEnvironment, wiremock: ContainerEnvironment
) -> AsyncIterator[WorkerContainer]:
    """The worker as it runs in production: it logs in as refund_worker, not as an admin."""
    settings = WorkerSettings.model_validate(
        {
            "WORKER_CORE_DATABASE_URL": test_databases.role_url(
                "refund_worker", TEST_DATABASES.core
            ),
            "WORKER_OPS_DATABASE_URL": test_databases.role_url("refund_worker", TEST_DATABASES.ops),
            "core_banking_url": wiremock.lane("core-banking", "ok"),
        }
    )
    container = build_worker_container(settings)
    yield container
    await container.close()


async def seed_approved_case(
    core_admin_engine: AsyncEngine,
    ops_admin_engine: AsyncEngine,
    member_id: int,
    lease_expires_at: datetime | None = None,
) -> UUID:
    ledger = Ledger(core_admin_engine, member_id)
    checking = await ledger.open_checking()
    fee = await ledger.post(
        checking, Posting(FEE_DAY, "Fee Withdrawal ; Courtesy Pay fee", -SMALL_FEE)
    )
    conversation = await ledger.message(MESSAGE_SENT_AT, chosen_transaction_id=fee)
    return await seed_approved_refund(
        ops_admin_engine, member_id, conversation, SMALL_FEE, fee, lease_expires_at
    )


async def case_status(ops_admin_engine: AsyncEngine, case_id: UUID) -> str:
    async with ops_admin_engine.connect() as connection:
        status = await connection.scalar(select(Case.status).where(Case.id == case_id))
    return str(status)


async def test_an_approved_refund_that_posts_resolves_the_case(
    worker: WorkerContainer,
    core_admin_engine: AsyncEngine,
    ops_admin_engine: AsyncEngine,
    member_id: int,
) -> None:
    case_id = await seed_approved_case(core_admin_engine, ops_admin_engine, member_id)

    await worker.dispatcher.cycle()

    assert await case_status(ops_admin_engine, case_id) == "resolved"


async def test_a_refund_that_posted_before_the_worker_stopped_resolves_the_case_at_startup(
    worker: WorkerContainer,
    core_admin_engine: AsyncEngine,
    ops_admin_engine: AsyncEngine,
    member_id: int,
) -> None:
    expired_lease = datetime.now(UTC) - timedelta(minutes=5)
    case_id = await seed_approved_case(
        core_admin_engine, ops_admin_engine, member_id, expired_lease
    )

    await worker.dispatcher.reconcile()

    assert await case_status(ops_admin_engine, case_id) == "resolved"
