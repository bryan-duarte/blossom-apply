from uuid import UUID

from sqlalchemy import Integer, Select, case, exists, func, insert, select, type_coerce, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from blossom.modules.policies.contract import (
    DocumentStatus,
    DocumentType,
    EmbeddedSection,
    PolicyChunkView,
    PolicyDocumentView,
)
from blossom.modules.policies.models import PolicyChunk, PolicyDocument

TS_CONFIG_BY_LANGUAGE = {"en": "english", "es": "spanish"}
DEFAULT_LANGUAGE = "en"
DOCUMENT_LIST_LIMIT = 100
BACKFILL_BATCH = 50
# The same gate as the agent search: a document waits for the second review before anyone
# outside the admin pages reads it.
PUBLISHED_STATUSES = (DocumentStatus.READY, DocumentStatus.READY_PARTIAL)


class DocumentsRepository:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def create(self, title: str, file_type: DocumentType, created_by: str) -> UUID:
        async with self._sessions.begin() as session:
            created = await session.execute(
                insert(PolicyDocument)
                .values(
                    title=title,
                    file_type=file_type,
                    status=DocumentStatus.PROCESSING,
                    language=DEFAULT_LANGUAGE,
                    created_by=created_by,
                )
                .returning(PolicyDocument.id)
            )
            return created.scalar_one()

    async def save_sections(self, document_id: UUID, sections: list[EmbeddedSection]) -> None:
        async with self._sessions.begin() as session:
            language = await session.scalar(
                select(PolicyDocument.language).where(PolicyDocument.id == document_id)
            )
            document_language = language or DEFAULT_LANGUAGE
            await session.execute(
                insert(PolicyChunk),
                [
                    {
                        "document_id": document_id,
                        "ordinal": ordinal,
                        "heading": section.heading,
                        "content": section.content,
                        "language": document_language,
                        "ts_config": TS_CONFIG_BY_LANGUAGE[document_language],
                        "embedding": section.embedding,
                    }
                    for ordinal, section in enumerate(sections)
                ],
            )
            await session.execute(
                update(PolicyDocument)
                .where(PolicyDocument.id == document_id)
                .values(status=DocumentStatus.PENDING_REVIEW)
            )

    async def publish(self, session: AsyncSession, document_id: UUID, approved_by: str) -> bool:
        """Make a document that waits for review searchable. False when it does not wait."""
        missing = exists().where(
            PolicyChunk.document_id == document_id, PolicyChunk.embedding.is_(None)
        )
        published = await session.scalar(
            update(PolicyDocument)
            .where(
                PolicyDocument.id == document_id,
                PolicyDocument.status == DocumentStatus.PENDING_REVIEW,
            )
            .values(
                status=case((missing, DocumentStatus.READY_PARTIAL), else_=DocumentStatus.READY),
                approved_by=approved_by,
                approved_at=func.now(),
            )
            .returning(PolicyDocument.id)
        )
        return published is not None

    async def chunks_without_embedding(self) -> list[tuple[int, str]]:
        async with self._sessions() as session:
            rows = await session.execute(
                select(PolicyChunk.id, PolicyChunk.heading, PolicyChunk.content)
                .where(PolicyChunk.embedding.is_(None))
                .order_by(PolicyChunk.id)
                .limit(BACKFILL_BATCH)
            )
            return [(row.id, f"{row.heading}\n{row.content}") for row in rows]

    async def save_embeddings(self, vectors: dict[int, list[float]]) -> None:
        async with self._sessions.begin() as session:
            for chunk_id, vector in vectors.items():
                await session.execute(
                    update(PolicyChunk).where(PolicyChunk.id == chunk_id).values(embedding=vector)
                )
            missing = exists().where(
                PolicyChunk.document_id == PolicyDocument.id, PolicyChunk.embedding.is_(None)
            )
            await session.execute(
                update(PolicyDocument)
                .where(PolicyDocument.status == DocumentStatus.READY_PARTIAL, ~missing)
                .values(status=DocumentStatus.READY)
            )

    async def mark_failed(self, document_id: UUID, error_code: str) -> None:
        async with self._sessions.begin() as session:
            await session.execute(
                update(PolicyDocument)
                .where(PolicyDocument.id == document_id)
                .values(status=DocumentStatus.FAILED, error_code=error_code)
            )

    async def list_documents(self) -> list[PolicyDocumentView]:
        async with self._sessions() as session:
            rows = await session.execute(
                _document_views()
                .order_by(PolicyDocument.created_at.desc())
                .limit(DOCUMENT_LIST_LIMIT)
            )
            return [_view(document, chunk_count) for document, chunk_count in rows]

    async def find(self, document_id: UUID) -> PolicyDocumentView | None:
        async with self._sessions() as session:
            row = (
                await session.execute(_document_views().where(PolicyDocument.id == document_id))
            ).first()
        return _view(row[0], row[1]) if row else None

    async def published_sections(self, document_id: UUID) -> list[PolicyChunkView]:
        async with self._sessions() as session:
            rows = await session.execute(
                select(
                    PolicyChunk.id, PolicyDocument.title, PolicyChunk.heading, PolicyChunk.content
                )
                .join(PolicyDocument, PolicyDocument.id == PolicyChunk.document_id)
                .where(
                    PolicyChunk.document_id == document_id,
                    PolicyDocument.status.in_(PUBLISHED_STATUSES),
                )
                .order_by(PolicyChunk.ordinal)
            )
            return [
                PolicyChunkView(
                    chunk_id=chunk_id, document_title=title, heading=heading, content=content
                )
                for chunk_id, title, heading, content in rows
            ]


def _document_views() -> Select[PolicyDocument, int]:
    chunk_count = (
        select(func.count(PolicyChunk.id))
        .where(PolicyChunk.document_id == PolicyDocument.id)
        .scalar_subquery()
    )
    return select(PolicyDocument, type_coerce(chunk_count, Integer))


def _view(document: PolicyDocument, chunk_count: int) -> PolicyDocumentView:
    return PolicyDocumentView(
        id=document.id,
        title=document.title,
        file_type=document.file_type,
        status=document.status,
        error=document.error_code,
        chunk_count=chunk_count,
        created_by=document.created_by,
        created_at=document.created_at,
        approved_by=document.approved_by,
        approved_at=document.approved_at,
    )
