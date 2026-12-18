import asyncio
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from blossom.core.actor import Actor
from blossom.core.db.engines import UnitOfWork
from blossom.core.logging import get_logger
from blossom.modules.audit.client import AuditClient
from blossom.modules.audit.contract import AuditEntry
from blossom.modules.policies.chunking import split_into_sections
from blossom.modules.policies.contract import (
    DocumentType,
    EmbeddedSection,
    PolicyChunkView,
    PolicyDocumentView,
    PolicyHit,
    RuleSet,
    RuleSetsView,
    SaveRuleSet,
)
from blossom.modules.policies.documents import DocumentsRepository
from blossom.modules.policies.embeddings import EmbeddingsService
from blossom.modules.policies.errors import (
    DocumentNotFound,
    DocumentNotPendingReview,
    DocumentSelfApproval,
    DocumentUnreadable,
    EmbeddingsUnavailable,
)
from blossom.modules.policies.extract import (
    check_content,
    document_title,
    document_type,
    extract_text,
)
from blossom.modules.policies.rule_sets import RuleSetsRepository
from blossom.modules.policies.search import chunks_by_id, search_chunks

logger = get_logger(__name__)

DEFAULT_SEARCH_RESULTS = 5
EXTRACT_TIMEOUT_S = 20


class PoliciesService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        search_sessions: async_sessionmaker[AsyncSession],
        rule_sets: RuleSetsRepository,
        documents: DocumentsRepository,
        embeddings: EmbeddingsService,
        audit: AuditClient,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._search_sessions = search_sessions
        self._rule_sets = rule_sets
        self._documents = documents
        self._embeddings = embeddings
        self._audit = audit

    async def active_rule_set(self) -> RuleSet:
        return await self._rule_sets.active()

    async def rule_sets(self) -> RuleSetsView:
        history = await self._rule_sets.history()
        return RuleSetsView(active=await self._rule_sets.active(), history=history)

    async def save_rule_set(self, actor: Actor, command: SaveRuleSet) -> RuleSet:
        async with self._unit_of_work.transaction() as session:
            saved = await self._rule_sets.save_new_version(
                session, command.values, command.based_on_version, actor.id
            )
            await self._audit.record(
                session,
                AuditEntry(
                    actor=actor,
                    action="rules.saved",
                    entity_type="rule_set",
                    entity_id=str(saved.version),
                    data={"based_on_version": command.based_on_version},
                ),
            )
        return saved

    async def add_document(self, actor: Actor, filename: str, content: bytes) -> PolicyDocumentView:
        file_type = document_type(filename)
        check_content(content, file_type)
        document_id = await self._documents.create(document_title(filename), file_type, actor.id)
        document = await self._documents.find(document_id)
        assert document is not None
        return document

    async def approve_document(self, actor: Actor, document_id: UUID) -> PolicyDocumentView:
        """A second supervisor checks the text before the agent can search and quote it."""
        document = await self._documents.find(document_id)
        if document is None:
            raise DocumentNotFound()
        if document.created_by == actor.id:
            raise DocumentSelfApproval()
        async with self._unit_of_work.transaction() as session:
            if not await self._documents.publish(session, document_id, actor.id):
                raise DocumentNotPendingReview()
            await self._audit.record(
                session,
                AuditEntry(
                    actor=actor,
                    action="document.approved",
                    entity_type="policy_document",
                    entity_id=str(document_id),
                ),
            )
        approved = await self._documents.find(document_id)
        assert approved is not None
        return approved

    async def ingest(self, document_id: UUID, content: bytes, file_type: DocumentType) -> None:
        try:
            await self._ingest(document_id, content, file_type)
        except Exception:
            logger.exception("document_ingest_failed", extra={"document_id": str(document_id)})
            await self._documents.mark_failed(document_id, "ingest_failed")

    async def _ingest(self, document_id: UUID, content: bytes, file_type: DocumentType) -> None:
        document = await self._documents.find(document_id)
        if document is None:
            return
        # pypdf and the chunker are CPU work: run them off the event loop, so a large or
        # crafted file cannot stop the requests, event streams and run heartbeats.
        try:
            text = await asyncio.wait_for(
                asyncio.to_thread(extract_text, content, file_type), timeout=EXTRACT_TIMEOUT_S
            )
            sections = await asyncio.to_thread(split_into_sections, text, document.title)
        except DocumentUnreadable as exc:
            await self._documents.mark_failed(document_id, str(exc))
            return
        except TimeoutError:
            await self._documents.mark_failed(document_id, "document_extract_timed_out")
            return
        if not sections:
            await self._documents.mark_failed(document_id, "document_has_no_text")
            return
        embeddings = await self._embeddings.embed_all(
            [f"{section.heading}\n{section.content}" for section in sections]
        )
        missing = sum(vector is None for vector in embeddings)
        if missing:
            logger.warning(
                "document_saved_with_missing_embeddings",
                extra={"document_id": str(document_id), "missing": missing},
            )
        embedded_sections = [
            EmbeddedSection(heading=section.heading, content=section.content, embedding=vector)
            for section, vector in zip(sections, embeddings, strict=True)
        ]
        await self._documents.save_sections(document_id, embedded_sections)

    async def backfill_embeddings(self) -> int:
        """Embed the chunks that have no vector yet. Returns how many it completed."""
        chunks = await self._documents.chunks_without_embedding()
        if not chunks:
            return 0
        vectors = await self._embeddings.embed_all([text for _, text in chunks])
        done = {
            chunk_id: vector
            for (chunk_id, _), vector in zip(chunks, vectors, strict=True)
            if vector is not None
        }
        await self._documents.save_embeddings(done)
        return len(done)

    async def documents(self) -> list[PolicyDocumentView]:
        return await self._documents.list_documents()

    async def published_sections(self, document_id: UUID) -> list[PolicyChunkView]:
        return await self._documents.published_sections(document_id)

    async def search(self, query: str, top: int = DEFAULT_SEARCH_RESULTS) -> list[PolicyHit]:
        try:
            query_vector: list[float] | None = await self._embeddings.embed_query(query)
        except EmbeddingsUnavailable:
            query_vector = None
        async with self._search_sessions() as session:
            return await search_chunks(session, query, query_vector, top)

    async def chunks(self, chunk_ids: list[int]) -> dict[int, PolicyChunkView]:
        async with self._search_sessions() as session:
            return await chunks_by_id(session, chunk_ids)
