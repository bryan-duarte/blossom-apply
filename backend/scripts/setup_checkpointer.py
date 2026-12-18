"""Create the agent checkpoint tables in the agents database."""

import asyncio

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from blossom.core.settings import get_settings


async def main() -> None:
    settings = get_settings()
    async with AsyncConnectionPool(
        str(settings.agents_database_url),
        open=False,
        kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
    ) as pool:
        await AsyncPostgresSaver(pool).setup()  # type: ignore[arg-type]


if __name__ == "__main__":
    asyncio.run(main())
