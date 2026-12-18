"""Create, migrate and seed the test databases. Safe to run more than once.

The test databases live next to the app databases in the same Postgres, under their own names,
so a test run never touches the data of `make up`.
"""

import os
import subprocess
import sys

import asyncpg
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import create_async_engine

from blossom.modules.policies.contract import RuleValues
from blossom.modules.policies.models import PolicyRuleSet
from blossom_testkit.environment import (
    ASYNC_DRIVER,
    REPOSITORY_ROOT,
    TEST_DATABASES,
    ContainerEnvironment,
)

BOOTSTRAP_ROLES_SCRIPT = "packages/db/scripts/bootstrap_roles.py"
CORE_MIGRATIONS = "packages/db/alembic.core.ini"
OPS_MIGRATIONS = "packages/db/alembic.ops.ini"
FIRST_RULES_VERSION = 1
RULES_AUTHOR = "S02"


def _connect_rights() -> dict[str, tuple[str, ...]]:
    return {
        TEST_DATABASES.core: ("app_rw", "agent_ro", "refund_worker"),
        TEST_DATABASES.ops: ("app_rw", "agent_writer", "refund_worker"),
        TEST_DATABASES.agents: ("app_rw",),
    }


def _run_with_admin_url(environment: ContainerEnvironment, arguments: list[str]) -> None:
    """The migration scripts read ADMIN_DATABASE_URL; the test admin URL replaces it here only."""
    script_env = {**os.environ, "ADMIN_DATABASE_URL": environment.admin_url()}
    subprocess.run([sys.executable, *arguments], cwd=REPOSITORY_ROOT, env=script_env, check=True)


async def _ensure_databases(environment: ContainerEnvironment) -> None:
    connection = await asyncpg.connect(environment.admin_url())
    try:
        for database, roles in _connect_rights().items():
            exists = await connection.fetchval(
                "SELECT 1 FROM pg_database WHERE datname = $1", database
            )
            if not exists:
                await connection.execute(f'CREATE DATABASE "{database}"')
            await connection.execute(f'REVOKE ALL ON DATABASE "{database}" FROM PUBLIC')
            await connection.execute(
                f'GRANT CONNECT ON DATABASE "{database}" TO {", ".join(roles)}'
            )
    finally:
        await connection.close()
    agents = await asyncpg.connect(environment.admin_url(TEST_DATABASES.agents))
    try:
        await agents.execute("GRANT USAGE, CREATE ON SCHEMA public TO app_rw")
    finally:
        await agents.close()


def _migrate(environment: ContainerEnvironment) -> None:
    for config, database in (
        (CORE_MIGRATIONS, TEST_DATABASES.core),
        (OPS_MIGRATIONS, TEST_DATABASES.ops),
    ):
        upgrade = ["-c", config, "-x", f"database={database}", "upgrade", "head"]
        _run_with_admin_url(environment, ["-m", "alembic", *upgrade])


async def _set_up_checkpointer(environment: ContainerEnvironment) -> None:
    async with AsyncConnectionPool(
        environment.role_url("app_rw", TEST_DATABASES.agents, driver="postgresql"),
        open=False,
        kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
    ) as pool:
        await AsyncPostgresSaver(pool).setup()  # type: ignore[arg-type]


async def _seed_first_rule_set(environment: ContainerEnvironment) -> None:
    engine = create_async_engine(environment.admin_url(TEST_DATABASES.ops, ASYNC_DRIVER))
    try:
        async with engine.begin() as connection:
            await connection.execute(
                insert(PolicyRuleSet)
                .values(
                    version=FIRST_RULES_VERSION,
                    values=RuleValues().model_dump(mode="json"),
                    created_by=RULES_AUTHOR,
                )
                .on_conflict_do_nothing(index_elements=["version"])
            )
    finally:
        await engine.dispose()


async def prepare_test_databases(environment: ContainerEnvironment) -> None:
    _run_with_admin_url(environment, [BOOTSTRAP_ROLES_SCRIPT])
    await _ensure_databases(environment)
    _migrate(environment)
    await _set_up_checkpointer(environment)
    await _seed_first_rule_set(environment)
