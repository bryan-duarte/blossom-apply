from functools import lru_cache
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, HttpUrl, PostgresDsn, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_CONFIG = SettingsConfigDict(env_file=".env", extra="ignore", frozen=True)


def _blank_to_none(raw: object) -> object:
    return None if raw == "" else raw


OptionalSecret = Annotated[SecretStr | None, BeforeValidator(_blank_to_none)]
OptionalText = Annotated[str | None, BeforeValidator(_blank_to_none)]


class PoolSize(BaseModel):
    model_config = ConfigDict(frozen=True)

    size: int = Field(ge=1)
    overflow: int = Field(ge=0)


class DatabaseSettings(BaseSettings):
    model_config = ENV_CONFIG

    core_url: PostgresDsn = Field(alias="CORE_DATABASE_URL")
    ops_url: PostgresDsn = Field(alias="OPS_DATABASE_URL")
    agent_core_url: PostgresDsn = Field(alias="AGENT_CORE_DATABASE_URL")
    agent_ops_url: PostgresDsn = Field(alias="AGENT_OPS_DATABASE_URL")
    agents_url: PostgresDsn = Field(alias="AGENTS_DATABASE_URL")
    statement_timeout_ms: int = Field(5000, alias="DB_STATEMENT_TIMEOUT_MS", gt=0)
    # Connections per process: app pools for each app engine, agent pools for each agent
    # engine, plus the checkpoint pool and one LISTEN connection. Keep the total of every task
    # under max_connections of the database, or put RDS Proxy or PgBouncer in front.
    app_pool: PoolSize = Field(default_factory=lambda: PoolSize(size=5, overflow=5))
    agent_pool: PoolSize = Field(default_factory=lambda: PoolSize(size=2, overflow=2))
    checkpoint_pool_max: int = Field(4, alias="DB_CHECKPOINT_POOL_MAX", ge=1)


class BedrockSettings(BaseSettings):
    model_config = ENV_CONFIG

    region: str = Field("us-east-1", alias="AWS_REGION")
    access_key_id: OptionalSecret = Field(None, alias="AWS_ACCESS_KEY_ID")
    secret_access_key: OptionalSecret = Field(None, alias="AWS_SECRET_ACCESS_KEY")
    guardrail_id: OptionalText = Field(None, alias="BEDROCK_GUARDRAIL_ID")
    guardrail_version: OptionalText = Field(None, alias="BEDROCK_GUARDRAIL_VERSION")
    embedding_model: str = Field("amazon.titan-embed-text-v2:0", alias="EMBEDDING_MODEL")


class JevSettings(BaseSettings):
    model_config = ENV_CONFIG

    api_key: OptionalSecret = Field(None, alias="OPENROUTER_API_KEY")
    model: str = Field("typesafe/jev-1.16", alias="JEV_MODEL")
    base_url: HttpUrl = Field(HttpUrl("https://openrouter.ai"), alias="OPENROUTER_BASE_URL")
    timeout_s: float = Field(10.0, alias="JEV_TIMEOUT_S", gt=0)


class AgentSettings(BaseSettings):
    model_config = ENV_CONFIG

    api_key: OptionalSecret = Field(None, alias="ANTHROPIC_API_KEY")
    model: str = Field("claude-haiku-5-5", alias="AGENT_MODEL")
    fallback_model: OptionalText = Field("claude-sonnet-5-5", alias="AGENT_FALLBACK_MODEL")
    call_timeout_s: float = Field(30.0, alias="AGENT_CALL_TIMEOUT_S", gt=0)
    run_timeout_s: float = Field(240.0, alias="AGENT_RUN_TIMEOUT_S", gt=0)
    max_retries: int = Field(0, alias="AGENT_MAX_RETRIES", ge=0)
    retry_attempts: int = Field(2, alias="AGENT_RETRY_ATTEMPTS", ge=0, le=5)
    feedback_model: str = Field("claude-haiku-5-5", alias="FEEDBACK_MODEL")


class LimitSettings(BaseSettings):
    model_config = ENV_CONFIG

    default_rate: str = Field("60/minute", alias="RATE_LIMIT_DEFAULT")
    sensitive_rate: str = Field("10/minute", alias="RATE_LIMIT_SENSITIVE")


class Settings(BaseSettings):
    model_config = ENV_CONFIG

    db: DatabaseSettings = Field(default_factory=DatabaseSettings)
    bedrock: BedrockSettings = Field(default_factory=BedrockSettings)
    jev: JevSettings = Field(default_factory=JevSettings)
    agent: AgentSettings = Field(default_factory=AgentSettings)
    limits: LimitSettings = Field(default_factory=LimitSettings)
    core_banking_url: HttpUrl = HttpUrl("http://core-banking-mock:8100")
    core_banking_timeout_s: float = Field(5.0, gt=0)
    cors_origins: list[str] = ["http://localhost:5173"]
    log_level: str = "INFO"


class DemoSettings(BaseSettings):
    """The one shared sign-in of the demo. Only the API reads it."""

    model_config = ENV_CONFIG

    email: str = Field(alias="DEMO_EMAIL", min_length=3)
    password: SecretStr = Field(alias="DEMO_PASSWORD", min_length=16)
    # A random key of its own: a leaked token must not let anyone test password guesses.
    session_secret: SecretStr = Field(alias="SESSION_SECRET", min_length=32)
    session_hours: int = Field(12, alias="DEMO_SESSION_HOURS", gt=0, le=168)


class WorkerSettings(BaseSettings):
    """The refund worker logs in as refund_worker and needs no other database or key."""

    model_config = ENV_CONFIG

    core_url: PostgresDsn = Field(alias="WORKER_CORE_DATABASE_URL")
    ops_url: PostgresDsn = Field(alias="WORKER_OPS_DATABASE_URL")
    statement_timeout_ms: int = Field(5000, alias="DB_STATEMENT_TIMEOUT_MS", gt=0)
    pool: PoolSize = Field(default_factory=lambda: PoolSize(size=2, overflow=2))
    core_banking_url: HttpUrl = HttpUrl("http://core-banking-mock:8100")
    core_banking_timeout_s: float = Field(5.0, gt=0)
    log_level: str = "INFO"


class McpSettings(BaseSettings):
    """The analyst MCP server. Each bearer token maps to one staff id; only the MCP reads it."""

    model_config = ENV_CONFIG

    staff_tokens: dict[str, str] = Field(alias="MCP_STAFF_TOKENS", min_length=1, repr=False)
    host: str = Field("127.0.0.1", alias="MCP_HOST")
    port: int = Field(8200, alias="MCP_PORT", gt=0, lt=65536)
    # Seals the confirmation state that the client sends back, so it cannot be changed.
    request_state_key: SecretStr = Field(alias="MCP_REQUEST_STATE_KEY", min_length=32)


class MigrationSettings(BaseSettings):
    model_config = ENV_CONFIG

    admin_database_url: PostgresDsn
    app_db_password: SecretStr
    agent_ro_db_password: SecretStr
    agent_writer_db_password: SecretStr
    refund_worker_db_password: SecretStr
    core_mock_db_password: SecretStr


class EvalSettings(BaseSettings):
    """The eval database set. Evals run from your machine, so every default is on localhost."""

    model_config = ENV_CONFIG

    admin_url: PostgresDsn = Field(alias="EVAL_ADMIN_DATABASE_URL")
    core_url: PostgresDsn = Field(alias="EVAL_CORE_DATABASE_URL")
    ops_url: PostgresDsn = Field(alias="EVAL_OPS_DATABASE_URL")
    agent_core_url: PostgresDsn = Field(alias="EVAL_AGENT_CORE_DATABASE_URL")
    agent_ops_url: PostgresDsn = Field(alias="EVAL_AGENT_OPS_DATABASE_URL")
    agents_url: PostgresDsn = Field(alias="EVAL_AGENTS_DATABASE_URL")
    core_banking_url: HttpUrl = Field(
        HttpUrl("http://localhost:8100"), alias="EVAL_CORE_BANKING_URL"
    )
    pass_threshold: float = Field(0.8, alias="EVAL_PASS_THRESHOLD", ge=0, le=1)


@lru_cache
def get_settings() -> Settings:
    return Settings()


def eval_settings() -> Settings:
    """The app settings with every database pointed at the eval set."""
    evals = EvalSettings()
    database = get_settings().db.model_copy(
        update={
            "core_url": evals.core_url,
            "ops_url": evals.ops_url,
            "agent_core_url": evals.agent_core_url,
            "agent_ops_url": evals.agent_ops_url,
            "agents_url": evals.agents_url,
        }
    )
    return get_settings().model_copy(
        update={"db": database, "core_banking_url": evals.core_banking_url}
    )


@lru_cache
def get_demo_settings() -> DemoSettings:
    return DemoSettings()
