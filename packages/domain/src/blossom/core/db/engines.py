from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from blossom.core.settings import DatabaseSettings


def make_engine(url: str, statement_timeout_ms: int) -> AsyncEngine:
    return create_async_engine(
        url,
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"server_settings": {"statement_timeout": str(statement_timeout_ms)}},
    )


@dataclass(frozen=True)
class Engines:
    core_app: AsyncEngine
    core_agent: AsyncEngine
    ops_app: AsyncEngine
    ops_agent: AsyncEngine

    @classmethod
    def from_settings(cls, db: DatabaseSettings) -> "Engines":
        return cls(
            core_app=make_engine(str(db.core_url), db.statement_timeout_ms),
            core_agent=make_engine(str(db.agent_core_url), db.statement_timeout_ms),
            ops_app=make_engine(str(db.ops_url), db.statement_timeout_ms),
            ops_agent=make_engine(str(db.agent_ops_url), db.statement_timeout_ms),
        )

    async def dispose(self) -> None:
        for engine in (self.core_app, self.core_agent, self.ops_app, self.ops_agent):
            await engine.dispose()


def session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


class UnitOfWork:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[AsyncSession]:
        async with self._sessions.begin() as session:
            yield session
