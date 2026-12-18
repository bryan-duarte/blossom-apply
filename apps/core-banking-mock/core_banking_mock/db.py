from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from core_banking_mock.settings import Settings

STATEMENT_TIMEOUT_MS = "5000"


def create_engine(settings: Settings) -> AsyncEngine:
    return create_async_engine(
        str(settings.core_mock_database_url),
        pool_pre_ping=True,
        connect_args={"server_settings": {"statement_timeout": STATEMENT_TIMEOUT_MS}},
    )


def session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


async def check_refund_table(engine: AsyncEngine) -> None:
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1 FROM mock_refunds LIMIT 0"))
