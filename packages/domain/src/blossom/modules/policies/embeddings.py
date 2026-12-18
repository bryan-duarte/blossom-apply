import asyncio
import json
import time
from typing import Any
from uuid import UUID

from botocore.exceptions import BotoCoreError, ClientError
from langsmith import traceable

from blossom.core.observability import current_context, elapsed_ms
from blossom.core.timeouts import with_timeout
from blossom.core.tracing import annotate, usage_of
from blossom.modules.ai_usage.client import AiUsageClient, TokenCounts, embedding_usage, price_call
from blossom.modules.policies.errors import EmbeddingsUnavailable
from blossom.modules.policies.models import EMBEDDING_DIMENSIONS

MAX_CONCURRENT_CALLS = 4
CALL_TIMEOUT_S = 12
CHUNK_ATTEMPTS = 3
RETRY_FIRST_DELAY_S = 0.5
TOKEN_COUNT_KEY = "inputTextTokenCount"


def _vector_size_only(payload: dict[str, Any] | None) -> dict[str, Any]:
    # A failed call has no output: the error of the run says what went wrong.
    if payload is None:
        return {}
    return {
        "dimensions": len(payload.get("embedding") or []),
        "input_tokens": payload.get(TOKEN_COUNT_KEY),
    }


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

    @traceable(name="titan-embedding", run_type="embedding", process_outputs=_vector_size_only)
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
        input_tokens = int(payload.get(TOKEN_COUNT_KEY) or 0)
        cost_usd = price_call(
            self._model_id,
            TokenCounts(uncached_input=input_tokens, cache_read=0, cache_write=0, output=0),
        )
        annotate(
            metadata={"ls_provider": "amazon_bedrock", "ls_model_name": self._model_id},
            usage=usage_of(cost_usd, input_tokens=input_tokens),
        )
        return dict(payload)

    async def embed_all(self, texts: list[str]) -> list[list[float] | None]:
        """One vector per text, or None for a text that failed after its retries."""
        results = await asyncio.gather(
            *(self._embed_with_retry(text) for text in texts), return_exceptions=True
        )
        return [None if isinstance(result, BaseException) else result for result in results]

    async def _embed_with_retry(self, text: str) -> list[float]:
        for attempt in range(1, CHUNK_ATTEMPTS + 1):
            try:
                return await self.embed(text)
            except EmbeddingsUnavailable:
                if attempt == CHUNK_ATTEMPTS:
                    raise
                await asyncio.sleep(RETRY_FIRST_DELAY_S * 2 ** (attempt - 1))
        raise AssertionError("unreachable")
