from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool
from pydantic import PostgresDsn

MIN_POOL_SIZE = 1


class Checkpoints:
    def __init__(self, url: PostgresDsn, max_pool_size: int) -> None:
        self._pool = AsyncConnectionPool(
            str(url),
            open=False,
            min_size=MIN_POOL_SIZE,
            max_size=max_pool_size,
            kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
        )
        self.saver = AsyncPostgresSaver(self._pool)  # type: ignore[arg-type]

    async def open(self) -> None:
        await self._pool.open()

    async def close(self) -> None:
        await self._pool.close()
