from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool
from pydantic import PostgresDsn

MAX_POOL_SIZE = 10


class Checkpoints:
    def __init__(self, url: PostgresDsn) -> None:
        self._pool = AsyncConnectionPool(
            str(url),
            open=False,
            max_size=MAX_POOL_SIZE,
            kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
        )
        self.saver = AsyncPostgresSaver(self._pool)  # type: ignore[arg-type]

    async def open(self) -> None:
        await self._pool.open()

    async def close(self) -> None:
        await self._pool.close()
