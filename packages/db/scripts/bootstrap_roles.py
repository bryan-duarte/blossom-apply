"""Create the database roles and their connect rights. Safe to run more than once."""

import asyncio

import asyncpg
from pydantic import SecretStr

from blossom.core.settings import MigrationSettings

CORE_DATABASE = "blossom_core"
OPS_DATABASE = "blossom_ops"
AGENTS_DATABASE = "blossom_agents"

CONNECT_RIGHTS = {
    CORE_DATABASE: ("app_rw", "agent_ro", "core_mock", "refund_worker"),
    OPS_DATABASE: ("app_rw", "agent_writer", "refund_worker"),
    AGENTS_DATABASE: ("app_rw",),
}


def _role_passwords(settings: MigrationSettings) -> dict[str, SecretStr]:
    return {
        "app_rw": settings.app_db_password,
        "agent_ro": settings.agent_ro_db_password,
        "agent_writer": settings.agent_writer_db_password,
        "refund_worker": settings.refund_worker_db_password,
        "core_mock": settings.core_mock_db_password,
    }


async def _ensure_role(conn: asyncpg.Connection, role: str, password: SecretStr) -> None:
    role_exists = await conn.fetchval("SELECT 1 FROM pg_roles WHERE rolname = $1", role)
    statement_template = (
        "ALTER ROLE %I LOGIN PASSWORD %L" if role_exists else "CREATE ROLE %I LOGIN PASSWORD %L"
    )
    statement = await conn.fetchval(
        "SELECT format($1, $2::text, $3::text)",
        statement_template,
        role,
        password.get_secret_value(),
    )
    await conn.execute(statement)


async def _grant_connect(conn: asyncpg.Connection) -> None:
    for database, roles in CONNECT_RIGHTS.items():
        await conn.execute(f"REVOKE ALL ON DATABASE {database} FROM PUBLIC")
        await conn.execute(f"GRANT CONNECT ON DATABASE {database} TO {', '.join(roles)}")


async def _let_app_own_checkpoints(settings: MigrationSettings) -> None:
    agents_url = str(settings.admin_database_url).rsplit("/", 1)[0] + f"/{AGENTS_DATABASE}"
    conn = await asyncpg.connect(agents_url)
    try:
        await conn.execute("GRANT USAGE, CREATE ON SCHEMA public TO app_rw")
    finally:
        await conn.close()


async def main() -> None:
    settings = MigrationSettings()
    conn = await asyncpg.connect(str(settings.admin_database_url))
    try:
        for role, password in _role_passwords(settings).items():
            await _ensure_role(conn, role, password)
        await _grant_connect(conn)
    finally:
        await conn.close()
    await _let_app_own_checkpoints(settings)


if __name__ == "__main__":
    asyncio.run(main())
