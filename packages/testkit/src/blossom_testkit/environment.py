"""Where the test containers listen. The defaults match `docker compose --profile test up`."""

import os
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.engine import URL

from blossom.core.settings import MigrationSettings

REPOSITORY_ROOT = Path(__file__).resolve().parents[4]
ASYNC_DRIVER = "postgresql+asyncpg"
PLAIN_DRIVER = "postgresql"
ADMIN_DATABASE = "postgres"


@dataclass(frozen=True)
class DatabaseNames:
    core: str = "blossom_test_core"
    ops: str = "blossom_test_ops"
    agents: str = "blossom_test_agents"


TEST_DATABASES = DatabaseNames()


@dataclass(frozen=True)
class ContainerEnvironment:
    postgres_host: str
    postgres_port: int
    admin_user: str
    admin_password: str
    wiremock_port: int
    role_passwords: dict[str, str]

    @classmethod
    def from_env(cls) -> "ContainerEnvironment":
        migration = MigrationSettings()
        return cls(
            postgres_host=os.environ.get("TEST_POSTGRES_HOST", "localhost"),
            postgres_port=int(os.environ.get("POSTGRES_PORT", "5432")),
            admin_user=os.environ.get("POSTGRES_USER", "blossom"),
            admin_password=os.environ.get("POSTGRES_PASSWORD", "blossom"),
            wiremock_port=int(os.environ.get("WIREMOCK_PORT", "8089")),
            role_passwords={
                "app_rw": migration.app_db_password.get_secret_value(),
                "agent_ro": migration.agent_ro_db_password.get_secret_value(),
                "agent_writer": migration.agent_writer_db_password.get_secret_value(),
                "refund_worker": migration.refund_worker_db_password.get_secret_value(),
            },
        )

    def admin_url(self, database: str = ADMIN_DATABASE, driver: str = PLAIN_DRIVER) -> str:
        return self._url(driver, self.admin_user, self.admin_password, database)

    def role_url(self, role: str, database: str, driver: str = ASYNC_DRIVER) -> str:
        return self._url(driver, role, self.role_passwords[role], database)

    @property
    def wiremock_url(self) -> str:
        return f"http://localhost:{self.wiremock_port}"

    def lane(self, service: str, scenario: str) -> str:
        """A base URL whose replies follow one WireMock scenario, for example ok or server-error."""
        return f"{self.wiremock_url}/lanes/{scenario}/{service}"

    def _url(self, driver: str, user: str, password: str, database: str) -> str:
        url = URL.create(
            driver,
            username=user,
            password=password,
            host=self.postgres_host,
            port=self.postgres_port,
            database=database,
        )
        return url.render_as_string(hide_password=False)
