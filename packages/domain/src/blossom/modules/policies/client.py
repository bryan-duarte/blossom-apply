from typing import Protocol
from uuid import UUID

from blossom.core.actor import Actor
from blossom.modules.policies.contract import (
    DocumentType,
    PolicyChunkView,
    PolicyDocumentView,
    PolicyHit,
    RuleSet,
    RuleSetsView,
    SaveRuleSet,
)


class PoliciesClient(Protocol):
    async def active_rule_set(self) -> RuleSet: ...

    async def search(self, query: str, top: int = ...) -> list[PolicyHit]: ...

    async def chunks(self, chunk_ids: list[int]) -> dict[int, PolicyChunkView]: ...


# Inbound: the use cases the API may call. The container exposes the module as this type.
class PolicyAdmin(Protocol):
    async def rule_sets(self) -> RuleSetsView: ...

    async def save_rule_set(self, actor: Actor, command: SaveRuleSet) -> RuleSet: ...

    async def documents(self) -> list[PolicyDocumentView]: ...

    async def add_document(
        self, actor: Actor, filename: str, content: bytes
    ) -> PolicyDocumentView: ...

    async def approve_document(self, actor: Actor, document_id: UUID) -> PolicyDocumentView: ...

    async def ingest(self, document_id: UUID, content: bytes, file_type: DocumentType) -> None: ...

    async def backfill_embeddings(self) -> int: ...

    async def search(self, query: str, top: int = ...) -> list[PolicyHit]: ...

    async def published_sections(self, document_id: UUID) -> list[PolicyChunkView]: ...
