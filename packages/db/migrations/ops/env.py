import asyncio
import importlib
import importlib.util
import pkgutil
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection, make_url
from sqlalchemy.ext.asyncio import async_engine_from_config

import blossom.modules
from blossom.core.db.ops_base import OpsBase
from blossom.core.settings import MigrationSettings

DATABASE_NAME = "blossom_ops"

config = context.config
admin_url = make_url(str(MigrationSettings().admin_database_url))
target_database = context.get_x_argument(as_dictionary=True).get("database", DATABASE_NAME)
migration_url = admin_url.set(drivername="postgresql+asyncpg", database=target_database)
config.set_main_option(
    "sqlalchemy.url", migration_url.render_as_string(hide_password=False).replace("%", "%%")
)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)


def import_module_tables() -> None:
    for module in pkgutil.iter_modules(blossom.modules.__path__):
        tables_module = f"blossom.modules.{module.name}.models"
        if importlib.util.find_spec(tables_module) is not None:
            importlib.import_module(tables_module)


import_module_tables()
target_metadata = OpsBase.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
