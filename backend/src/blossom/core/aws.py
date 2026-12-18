from contextlib import AsyncExitStack
from typing import Any

from aiobotocore.config import AioConfig
from aiobotocore.session import get_session
from botocore.exceptions import BotoCoreError

from blossom.core.logging import get_logger
from blossom.core.settings import BedrockSettings

CONNECT_TIMEOUT_S = 3
READ_TIMEOUT_S = 10
MAX_ATTEMPTS = 3

logger = get_logger(__name__)

RUNTIME_CONFIG = AioConfig(
    connect_timeout=CONNECT_TIMEOUT_S,
    read_timeout=READ_TIMEOUT_S,
    retries={"max_attempts": MAX_ATTEMPTS, "mode": "standard"},
)


class AiRuntime:
    def __init__(self, settings: BedrockSettings) -> None:
        self._settings = settings
        self._stack = AsyncExitStack()
        self.client: Any = None

    async def open(self) -> None:
        credentials = {}
        if self._settings.access_key_id and self._settings.secret_access_key:
            credentials = {
                "aws_access_key_id": self._settings.access_key_id.get_secret_value(),
                "aws_secret_access_key": self._settings.secret_access_key.get_secret_value(),
            }
        try:
            self.client = await self._stack.enter_async_context(
                get_session().create_client(
                    "bedrock-runtime",
                    region_name=self._settings.region,
                    config=RUNTIME_CONFIG,
                    **credentials,
                )
            )
        except BotoCoreError as exc:
            logger.warning("ai_runtime_unavailable", extra={"error_type": type(exc).__name__})

    async def close(self) -> None:
        await self._stack.aclose()
