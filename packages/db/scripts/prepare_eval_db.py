"""Create, migrate and seed the eval databases, or empty their data tables with --reset.

Runs from your machine against the EVAL_* URLs. Safe to run more than once.
"""

import argparse
import asyncio
import os
import re
import subprocess
import sys
from pathlib import Path

import asyncpg
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool
from pydantic import PostgresDsn
from seed_policies import seed_policies
from sqlalchemy import func, select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

from blossom.core.db.data_reset import truncate_data_tables
from blossom.core.logging import configure_logging, get_logger
from blossom.core.settings import EvalSettings
from blossom.modules.policies.models import PolicyChunk

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
MIGRATION_CONFIGS = ("packages/db/alembic.core.ini", "packages/db/alembic.ops.ini")
DATABASE_NAME_PATTERN = re.compile(r"^[a-z_][a-z0-9_]*$")
PLAIN_DRIVER = "postgresql"
ASYNC_DRIVER = "postgresql+asyncpg"

logger = get_logger(__name__)


def database_name(url: PostgresDsn) -> str:
    name = make_url(str(url)).database or ""
    if not DATABASE_NAME_PATTERN.fullmatch(name):
        raise ValueError(f"not a plain database name: {name!r}")
    return name


def admin_url_for(settings: EvalSettings, database: str, driver: str = PLAIN_DRIVER) -> str:
    admin_url = make_url(str(settings.admin_url)).set(drivername=driver, database=database)
    return admin_url.render_as_string(hide_password=False)


def connect_rights(settings: EvalSettings) -> dict[str, tuple[str, ...]]:
    return {
        database_name(settings.core_url): ("app_rw", "agent_ro"),
        database_name(settings.ops_url): ("app_rw", "agent_writer"),
        database_name(settings.agents_url): ("app_rw",),
    }


async def ensure_databases(settings: EvalSettings) -> None:
    connection = await asyncpg.connect(str(settings.admin_url))
    try:
        for database, roles in connect_rights(settings).items():
            exists = await connection.fetchval(
                "SELECT 1 FROM pg_database WHERE datname = $1", database
            )
            if not exists:
                await connection.execute(f'CREATE DATABASE "{database}"')
                logger.info("eval_database_created", extra={"database": database})
            await connection.execute(f'REVOKE ALL ON DATABASE "{database}" FROM PUBLIC')
            grantees = ", ".join(roles)
            await connection.execute(f'GRANT CONNECT ON DATABASE "{database}" TO {grantees}')
    finally:
        await connection.close()
    agents_connection = await asyncpg.connect(
        admin_url_for(settings, database_name(settings.agents_url))
    )
    try:
        await agents_connection.execute("GRANT USAGE, CREATE ON SCHEMA public TO app_rw")
    finally:
        await agents_connection.close()


def migrate(settings: EvalSettings) -> None:
    """Alembic reads ADMIN_DATABASE_URL, so the eval admin URL replaces it for this run only."""
    alembic_env = {**os.environ, "ADMIN_DATABASE_URL": str(settings.admin_url)}
    targets = zip(
        MIGRATION_CONFIGS,
        (database_name(settings.core_url), database_name(settings.ops_url)),
        strict=True,
    )
    for config, database in targets:
        upgrade = ["-c", config, "-x", f"database={database}", "upgrade", "head"]
        subprocess.run(
            [sys.executable, "-m", "alembic", *upgrade],
            cwd=REPOSITORY_ROOT,
            env=alembic_env,
            check=True,
        )


async def setup_checkpointer(settings: EvalSettings) -> None:
    async with AsyncConnectionPool(
        str(settings.agents_url),
        open=False,
        kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
    ) as pool:
        await AsyncPostgresSaver(pool).setup()  # type: ignore[arg-type]


async def seed_policies_once(settings: EvalSettings) -> None:
    """The seed calls Bedrock Titan for the embeddings, so it runs only on an empty set."""
    engine = create_async_engine(
        admin_url_for(settings, database_name(settings.ops_url), ASYNC_DRIVER)
    )
    try:
        async with engine.connect() as connection:
            chunk_count = await connection.scalar(select(func.count()).select_from(PolicyChunk))
        if chunk_count:
            logger.info("eval_policies_already_seeded", extra={"chunks": chunk_count})
            return
        await seed_policies(engine)
    finally:
        await engine.dispose()


async def reset(settings: EvalSettings) -> None:
    for database in connect_rights(settings):
        emptied = await truncate_data_tables(admin_url_for(settings, database, ASYNC_DRIVER))
        logger.info("eval_database_reset", extra={"database": database, "tables": len(emptied)})


async def prepare(settings: EvalSettings) -> None:
    await ensure_databases(settings)
    migrate(settings)
    await setup_checkpointer(settings)
    await seed_policies_once(settings)
    logger.info("eval_databases_ready", extra={"databases": list(connect_rights(settings))})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reset", action="store_true", help="empty the data tables only")
    arguments = parser.parse_args()
    configure_logging("INFO")
    settings = EvalSettings()
    asyncio.run(reset(settings) if arguments.reset else prepare(settings))


if __name__ == "__main__":
    main()
