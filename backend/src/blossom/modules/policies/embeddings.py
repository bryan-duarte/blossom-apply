import asyncio
import json
from typing import Any

from botocore.exceptions import BotoCoreError, ClientError

from blossom.core.timeouts import with_timeout
from blossom.modules.policies.errors import EmbeddingsUnavailable
from blossom.modules.policies.models import EMBEDDING_DIMENSIONS

MAX_CONCURRENT_CALLS = 4
CALL_TIMEOUT_S = 12


class EmbeddingsService:
    def __init__(self, runtime: Any, model_id: str) -> None:
        self._runtime = runtime
        self._model_id = model_id
        self._slots = asyncio.Semaphore(MAX_CONCURRENT_CALLS)

    async def embed(self, text: str) -> list[float]:
        if self._runtime is None:
            raise EmbeddingsUnavailable("embeddings_not_configured")
        body = json.dumps(
            {"inputText": text, "dimensions": EMBEDDING_DIMENSIONS, "normalize": True}
        )
        async with self._slots:
            try:
                response = await with_timeout(
                    self._runtime.invoke_model(modelId=self._model_id, body=body),
                    seconds=CALL_TIMEOUT_S,
                )
                payload = json.loads(await response["body"].read())
            except (BotoCoreError, ClientError, TimeoutError) as exc:
                raise EmbeddingsUnavailable(type(exc).__name__) from exc
        embedding: list[float] = payload["embedding"]
        return embedding

    async def embed_all(self, texts: list[str]) -> list[list[float]] | None:
        try:
            return list(await asyncio.gather(*(self.embed(text) for text in texts)))
        except EmbeddingsUnavailable:
            return None
