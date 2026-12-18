from pydantic import PostgresDsn
from sqlalchemy.engine import make_url

from blossom.core.db.data_reset import truncate_data_tables
from blossom.core.settings import EvalSettings

ASYNC_DRIVER = "postgresql+asyncpg"


def admin_url_for(evals: EvalSettings, app_url: PostgresDsn) -> str:
    """The admin login on the database that an app URL names."""
    database = make_url(str(app_url)).database
    admin_url = make_url(str(evals.admin_url)).set(drivername=ASYNC_DRIVER, database=database)
    return admin_url.render_as_string(hide_password=False)


async def reset_eval_databases(evals: EvalSettings) -> None:
    for app_url in (evals.core_url, evals.ops_url, evals.agents_url):
        await truncate_data_tables(admin_url_for(evals, app_url))
