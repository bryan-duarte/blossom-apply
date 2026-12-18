import asyncio
import json
import time
from typing import Any
from uuid import UUID

from botocore.exceptions import BotoCoreError, ClientError

from blossom.core.costs import TokenCounts, price_call
from blossom.core.observability import current_context, elapsed_ms
from blossom.core.timeouts import with_timeout
from blossom.core.usage_rows import embedding_usage
from blossom.modules.ai_usage.client import AiUsageClient
from blossom.modules.policies.errors import EmbeddingsUnavailable
from blossom.modules.policies.models import EMBEDDING_DIMENSIONS

MAX_CONCURRENT_CALLS = 4
CALL_TIMEOUT_S = 12
TOKEN_COUNT_KEY = "inputTextTokenCount"


class EmbeddingsService:
    def __init__(self, runtime: Any, model_id: str, usage: AiUsageClient) -> None:
        self._runtime = runtime
        self._model_id = model_id
        self._usage = usage
        self._slots = asyncio.Semaphore(MAX_CONCURRENT_CALLS)

    async def embed(self, text: str) -> list[float]:
        embedding: list[float] = (await self._invoke(text))["embedding"]
        return embedding

    async def embed_query(self, query: str) -> list[float]:
        started_at = time.monotonic()
        payload = await self._invoke(query)
        await self._record_query_usage(
            int(payload.get(TOKEN_COUNT_KEY) or 0), elapsed_ms(started_at)
        )
        embedding: list[float] = payload["embedding"]
        return embedding

    async def _record_query_usage(self, input_tokens: int, latency_ms: int) -> None:
        bound = current_context()
        if "case_id" not in bound:
            return
        run_id = UUID(bound["run_id"]) if "run_id" in bound else None
        cost_usd = price_call(
            self._model_id,
            TokenCounts(uncached_input=input_tokens, cache_read=0, cache_write=0, output=0),
        )
        await self._usage.record(
            embedding_usage(
                UUID(bound["case_id"]),
                run_id,
                self._model_id,
                input_tokens,
                latency_ms,
                cost_usd,
            )
        )

    async def _invoke(self, text: str) -> dict[str, Any]:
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
        return dict(payload)

    async def embed_all(self, texts: list[str]) -> list[list[float]] | None:
        try:
            return list(await asyncio.gather(*(self.embed(text) for text in texts)))
        except EmbeddingsUnavailable:
            return None
