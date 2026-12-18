"""Empty the data tables of a database and keep its reference tables. Only the eval set uses it."""

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

REFERENCE_TABLES = frozenset(
    {
        "alembic_version",
        "staff",
        "policy_rule_sets",
        "policy_documents",
        "policy_chunks",
        "checkpoint_migrations",
    }
)


async def truncate_data_tables(database_url: str) -> list[str]:
    """No CASCADE: a reference table that points at a data table stops the reset, loudly."""
    engine = create_async_engine(database_url)
    try:
        async with engine.begin() as connection:
            public_tables = await connection.scalars(
                text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
            )
            data_tables = sorted(set(public_tables) - REFERENCE_TABLES)
            if data_tables:
                quoted_names = ", ".join(f'"{name}"' for name in data_tables)
                await connection.execute(text(f"TRUNCATE {quoted_names} RESTART IDENTITY"))
    finally:
        await engine.dispose()
    return data_tables
