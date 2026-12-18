"""The pytest plugin of the Blossom tests. The folder of a test sets its tier marker."""

import asyncio
import secrets
from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from blossom_testkit.databases import prepare_test_databases
from blossom_testkit.environment import ASYNC_DRIVER, TEST_DATABASES, ContainerEnvironment

INTEGRATION_FOLDER = "/tests/integration/"
FIRST_TEST_MEMBER_ID = 100_000_000
TEST_MEMBER_ID_RANGE = 800_000_000
WIREMOCK_START_HINT = "Start the test containers: docker compose --profile test up -d --wait"


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers", "integration: needs the test containers (Postgres and WireMock)"
    )


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        if INTEGRATION_FOLDER in item.path.as_posix():
            item.add_marker(pytest.mark.integration)


@pytest.fixture(scope="session")
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(scope="session")
def containers() -> ContainerEnvironment:
    return ContainerEnvironment.from_env()


@pytest.fixture(scope="session")
def test_databases(containers: ContainerEnvironment) -> ContainerEnvironment:
    asyncio.run(prepare_test_databases(containers))
    return containers


@pytest.fixture(scope="session")
def wiremock(containers: ContainerEnvironment) -> ContainerEnvironment:
    try:
        httpx.get(f"{containers.wiremock_url}/__admin/health").raise_for_status()
    except httpx.HTTPError as exc:
        raise RuntimeError(WIREMOCK_START_HINT) from exc
    return containers


@pytest.fixture
def member_id() -> int:
    """A member id of this test only, so a test reads and asserts only its own rows."""
    return FIRST_TEST_MEMBER_ID + secrets.randbelow(TEST_MEMBER_ID_RANGE)


@pytest.fixture
async def core_admin_engine(test_databases: ContainerEnvironment) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(test_databases.admin_url(TEST_DATABASES.core, ASYNC_DRIVER))
    yield engine
    await engine.dispose()


@pytest.fixture
async def ops_admin_engine(test_databases: ContainerEnvironment) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(test_databases.admin_url(TEST_DATABASES.ops, ASYNC_DRIVER))
    yield engine
    await engine.dispose()


@pytest.fixture
async def agent_core_sessions(
    test_databases: ContainerEnvironment,
) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    """The read-only agent role, as the refund rules read the core database in production."""
    engine = create_async_engine(test_databases.role_url("agent_ro", TEST_DATABASES.core))
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()
