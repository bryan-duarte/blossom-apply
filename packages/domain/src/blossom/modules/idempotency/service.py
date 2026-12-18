import hashlib
import json
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from blossom.core.errors import Conflict, IdempotencyMismatch
from blossom.modules.idempotency.contract import ClaimResult, KeyStatus, StoredResponse
from blossom.modules.idempotency.models import IdempotencyKey


def request_hash(body: dict[str, Any]) -> str:
    canonical_body = json.dumps(body, sort_keys=True, default=str)
    return hashlib.sha256(canonical_body.encode()).hexdigest()


class IdempotencyService:
    def hash_body(self, body: dict[str, Any]) -> str:
        return request_hash(body)

    async def claim(
        self, session: AsyncSession, principal: str, key: str, body_hash: str
    ) -> ClaimResult:
        inserted_key = await session.scalar(
            insert(IdempotencyKey)
            .values(
                principal=principal, key=key, request_hash=body_hash, status=KeyStatus.PROCESSING
            )
            .on_conflict_do_nothing(index_elements=["principal", "key"])
            .returning(IdempotencyKey.key)
        )
        if inserted_key is not None:
            return ClaimResult(claimed=True)
        stored_key = await session.scalar(
            select(IdempotencyKey).where(
                IdempotencyKey.principal == principal, IdempotencyKey.key == key
            )
        )
        if stored_key is None or stored_key.request_hash != body_hash:
            raise IdempotencyMismatch("idempotency_key_reused")
        if stored_key.status == KeyStatus.PROCESSING or stored_key.response_code is None:
            raise Conflict("request_in_progress")
        stored = StoredResponse(code=stored_key.response_code, body=stored_key.response_body or {})
        return ClaimResult(claimed=False, stored=stored)

    async def complete(
        self, session: AsyncSession, principal: str, key: str, response: StoredResponse
    ) -> None:
        await session.execute(
            update(IdempotencyKey)
            .where(IdempotencyKey.principal == principal, IdempotencyKey.key == key)
            .values(
                status=KeyStatus.COMPLETED,
                response_code=response.code,
                response_body=response.body,
            )
        )
