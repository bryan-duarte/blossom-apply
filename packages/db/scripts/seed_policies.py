"""Load the first refund rule set and the policy documents. Safe to run more than once."""

import asyncio
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from blossom.core.aws import AiRuntime
from blossom.core.db.engines import UnitOfWork, session_factory
from blossom.core.settings import BedrockSettings, MigrationSettings
from blossom.modules.ai_usage.repository import AiUsageRepository
from blossom.modules.ai_usage.service import AiUsageService
from blossom.modules.audit.service import AuditService
from blossom.modules.policies.contract import RuleValues
from blossom.modules.policies.documents import DocumentsRepository
from blossom.modules.policies.embeddings import EmbeddingsService
from blossom.modules.policies.extract import document_title, document_type
from blossom.modules.policies.models import PolicyDocument, PolicyRuleSet
from blossom.modules.policies.rule_sets import RuleSetsRepository
from blossom.modules.policies.service import PoliciesService

OPS_DATABASE = "blossom_ops"
FIRST_VERSION = 1
SEED_AUTHOR = "S02"
SEED_DOCUMENTS = Path(__file__).resolve().parent.parent / "seed" / "policies"


async def _seed_rule_set(engine: AsyncEngine) -> None:
    async with engine.begin() as connection:
        await connection.execute(
            insert(PolicyRuleSet)
            .values(
                version=FIRST_VERSION,
                values=RuleValues().model_dump(mode="json"),
                created_by=SEED_AUTHOR,
            )
            .on_conflict_do_nothing(index_elements=["version"])
        )


async def _seed_documents(engine: AsyncEngine) -> None:
    sessions = session_factory(engine)
    async with sessions() as session:
        existing_titles = set(await session.scalars(select(PolicyDocument.title)))
    runtime = AiRuntime(BedrockSettings())
    await runtime.open()
    try:
        documents = DocumentsRepository(sessions)
        policies = PoliciesService(
            UnitOfWork(sessions),
            sessions,
            RuleSetsRepository(sessions),
            documents,
            EmbeddingsService(
                runtime.client,
                BedrockSettings().embedding_model,
                AiUsageService(AiUsageRepository(sessions)),
            ),
            AuditService(),
        )
        for path in sorted(SEED_DOCUMENTS.glob("*.md")):
            title = document_title(path.name)
            if title in existing_titles:
                continue
            file_type = document_type(path.name)
            document_id = await documents.create(title, file_type, SEED_AUTHOR)
            await policies.ingest(document_id, path.read_bytes(), file_type)
            # The seed documents ship with the app, so they skip the second review.
            async with sessions.begin() as session:
                await documents.publish(session, document_id, SEED_AUTHOR)
    finally:
        await runtime.close()


async def seed_policies(engine: AsyncEngine) -> None:
    await _seed_rule_set(engine)
    await _seed_documents(engine)


async def main() -> None:
    admin_url = make_url(str(MigrationSettings().admin_database_url))
    engine = create_async_engine(
        admin_url.set(drivername="postgresql+asyncpg", database=OPS_DATABASE)
    )
    try:
        await seed_policies(engine)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
