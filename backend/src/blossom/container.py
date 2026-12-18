from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from blossom.core.aws import AiRuntime
from blossom.core.db.engines import Engines, UnitOfWork, session_factory
from blossom.core.settings import Settings
from blossom.modules.audit.service import AuditService
from blossom.modules.guardrails.service import GuardrailsService
from blossom.modules.idempotency.service import IdempotencyService


@dataclass
class Container:
    settings: Settings
    engines: Engines
    core_sessions: async_sessionmaker[AsyncSession]
    ops_sessions: async_sessionmaker[AsyncSession]
    ops_unit_of_work: UnitOfWork
    idempotency: IdempotencyService
    audit: AuditService
    ai_runtime: AiRuntime
    guardrails: GuardrailsService

    async def close(self) -> None:
        await self.ai_runtime.close()
        await self.engines.dispose()


async def build_container(settings: Settings) -> Container:
    engines = Engines.from_settings(settings.db)
    ops_sessions = session_factory(engines.ops_app)
    ai_runtime = AiRuntime(settings.bedrock)
    await ai_runtime.open()
    return Container(
        settings=settings,
        engines=engines,
        core_sessions=session_factory(engines.core_app),
        ops_sessions=ops_sessions,
        ops_unit_of_work=UnitOfWork(ops_sessions),
        idempotency=IdempotencyService(),
        audit=AuditService(),
        ai_runtime=ai_runtime,
        guardrails=GuardrailsService(
            ai_runtime.client, settings.bedrock.guardrail_id, settings.bedrock.guardrail_version
        ),
    )
