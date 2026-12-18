"""Load the first refund rule set. Safe to run more than once."""

import asyncio

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

from blossom.contracts.policies import RuleValues
from blossom.core.settings import MigrationSettings
from blossom.modules.policies.models import PolicyRuleSet

OPS_DATABASE = "blossom_ops"
FIRST_VERSION = 1
SEED_AUTHOR = "S02"


async def main() -> None:
    admin_url = make_url(str(MigrationSettings().admin_database_url))
    engine = create_async_engine(
        admin_url.set(drivername="postgresql+asyncpg", database=OPS_DATABASE)
    )
    try:
        async with engine.begin() as connection:
            await connection.execute(
                insert(PolicyRuleSet)
                .values(
                    version=FIRST_VERSION,
                    values=RuleValues().model_dump(mode="json"),
                    created_by=SEED_AUTHOR,
                )
                .on_conflict_do_nothing(index_elements=["version"])
            )
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
