"""Empty the data tables of a database and keep its reference tables. Only the eval set uses it."""

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

from blossom.core.errors import NotAnEvalDatabase

EVAL_DATABASE_PREFIX = "blossom_eval_"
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
    """No CASCADE: a reference table that points at a data table stops the reset, loudly.

    It refuses any database outside the eval set, so a copied URL cannot empty real data.
    """
    database = make_url(database_url).database or ""
    if not database.startswith(EVAL_DATABASE_PREFIX):
        raise NotAnEvalDatabase(database)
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
