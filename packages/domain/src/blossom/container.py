import asyncio
from dataclasses import dataclass

import httpx
from pydantic import PostgresDsn
from sqlalchemy.ext.asyncio import AsyncEngine

from blossom.core.aws import AiRuntime
from blossom.core.db.checkpointer import Checkpoints
from blossom.core.db.engines import Engines, UnitOfWork, make_engine, session_factory
from blossom.core.logging import get_logger
from blossom.core.settings import Settings, WorkerSettings
from blossom.core.typed_decisions import TypedDecisionsClient
from blossom.modules.accounts.client import AccountQueries
from blossom.modules.accounts.repository import AccountsRepository
from blossom.modules.accounts.service import AccountsService
from blossom.modules.ai_usage.repository import AiUsageRepository
from blossom.modules.ai_usage.service import AiUsageService
from blossom.modules.audit.service import AuditService
from blossom.modules.cases.client import CaseQueries
from blossom.modules.cases.repository import CasesRepository
from blossom.modules.cases.service import CasesService
from blossom.modules.conversations.client import ConversationCommands
from blossom.modules.conversations.repository import ConversationsRepository
from blossom.modules.conversations.service import ConversationsService
from blossom.modules.decisions.client import DecisionCommands
from blossom.modules.decisions.repository import DecisionsRepository
from blossom.modules.decisions.service import DecisionsService
from blossom.modules.eval_feedback.client import EvalFeedbackCommands
from blossom.modules.eval_feedback.drafter import GoldenCaseDrafter
from blossom.modules.eval_feedback.repository import EvalCandidatesRepository
from blossom.modules.eval_feedback.service import EvalFeedbackService
from blossom.modules.guardrails.service import GuardrailsService
from blossom.modules.idempotency.service import IdempotencyService
from blossom.modules.intake.client import IntakeCommands
from blossom.modules.intake.service import IntakeService
from blossom.modules.investigation.agent import build_agent
from blossom.modules.investigation.client import InvestigationCommands
from blossom.modules.investigation.facts_cache import RunFactsCache
from blossom.modules.investigation.outcomes import RunOutcomes
from blossom.modules.investigation.runner import AgentRunner
from blossom.modules.investigation.runs import RunsRepository
from blossom.modules.investigation.service import InvestigationService
from blossom.modules.investigation.tools import InvestigationTools
from blossom.modules.members.core_banking import CoreBankingClient
from blossom.modules.model_comparisons.client import ModelComparisonsAdmin
from blossom.modules.model_comparisons.repository import ModelComparisonsRepository
from blossom.modules.model_comparisons.service import ModelComparisonsService
from blossom.modules.policies.client import PolicyAdmin
from blossom.modules.policies.documents import DocumentsRepository
from blossom.modules.policies.embeddings import EmbeddingsService
from blossom.modules.policies.rule_sets import RuleSetsRepository
from blossom.modules.policies.service import PoliciesService
from blossom.modules.refund_requests.evidence_check import EvidenceChecker
from blossom.modules.refund_requests.repository import RefundRequestsRepository
from blossom.modules.refund_requests.service import RefundRequestsService
from blossom.modules.refund_requests.views import RefundRequestViews
from blossom.modules.refund_rules.facts import RefundFactsBuilder
from blossom.modules.refund_rules.service import RefundRulesService
from blossom.modules.refunds.dispatcher import RefundDispatcher
from blossom.modules.refunds.repository import RefundsRepository
from blossom.modules.run_events.client import RunEventsFeed
from blossom.modules.run_events.listener import RunEventsListener
from blossom.modules.run_events.service import RunEventsService
from blossom.modules.run_events.store import RunEventsStore
from blossom.modules.screening.service import ScreeningService
from blossom.modules.staff.client import StaffAdmin
from blossom.modules.staff.repository import StaffRepository
from blossom.modules.staff.service import StaffService

REAPER_INTERVAL_S = 30

logger = get_logger(__name__)


@dataclass
class Resources:
    """The connections and clients the API process opens, closed in reverse order."""

    engines: Engines
    checkpoints: Checkpoints
    run_events_listener: RunEventsListener
    core_banking_http: httpx.AsyncClient
    jev_http: httpx.AsyncClient
    ai_runtime: AiRuntime
    feedback_drafter: GoldenCaseDrafter

    async def close(self) -> None:
        await self.checkpoints.close()
        await self.feedback_drafter.close()
        await self.run_events_listener.stop()
        await self.core_banking_http.aclose()
        await self.jev_http.aclose()
        await self.ai_runtime.close()
        await self.engines.dispose()


@dataclass
class Container:
    """What the API may call. Each field is the inbound Protocol of one module (its client.py),
    so a router can call only the use cases that Protocol declares, never a service method."""

    conversations: ConversationCommands
    cases: CaseQueries
    intake: IntakeCommands
    investigation: InvestigationCommands
    policies: PolicyAdmin
    run_events: RunEventsFeed
    decisions: DecisionCommands
    accounts: AccountQueries
    staff: StaffAdmin
    eval_feedback: EvalFeedbackCommands
    model_comparisons: ModelComparisonsAdmin
    resources: Resources

    async def close(self) -> None:
        await self.resources.close()

    async def reap_stale_runs_forever(self) -> None:
        """Every process that runs the agent also fails its runs that stopped without an end."""
        while True:
            try:
                await self.investigation.reap_stale_runs()
            except Exception:
                logger.exception("reaper_failed")
            await asyncio.sleep(REAPER_INTERVAL_S)


def _plain_dsn(url: PostgresDsn) -> str:
    return str(url).replace("postgresql+asyncpg://", "postgresql://", 1)


async def build_container(settings: Settings) -> Container:
    engines = Engines.from_settings(settings.db)
    core_sessions = session_factory(engines.core_app)
    ops_sessions = session_factory(engines.ops_app)
    ops_unit_of_work = UnitOfWork(ops_sessions)
    ai_runtime = AiRuntime(settings.bedrock)
    await ai_runtime.open()
    jev_http = httpx.AsyncClient(base_url=str(settings.jev.base_url))
    core_banking_http = httpx.AsyncClient(
        base_url=str(settings.core_banking_url), timeout=settings.core_banking_timeout_s
    )
    run_events_listener = RunEventsListener(_plain_dsn(settings.db.ops_url))
    await run_events_listener.start()
    checkpoints = Checkpoints(settings.db.agents_url, settings.db.checkpoint_pool_max)
    await checkpoints.open()

    jev_api_key = settings.jev.api_key.get_secret_value() if settings.jev.api_key else None
    typed_decisions = TypedDecisionsClient(
        jev_http, jev_api_key, settings.jev.model, settings.jev.timeout_s
    )
    audit = AuditService()
    ai_usage = AiUsageService(AiUsageRepository(ops_sessions))
    idempotency = IdempotencyService()
    guardrails = GuardrailsService(
        ai_runtime.client, settings.bedrock.guardrail_id, settings.bedrock.guardrail_version
    )
    screening = ScreeningService(typed_decisions)
    runs = RunsRepository(ops_sessions)
    policies = PoliciesService(
        ops_unit_of_work,
        session_factory(engines.ops_agent),
        RuleSetsRepository(ops_sessions),
        DocumentsRepository(ops_sessions),
        EmbeddingsService(ai_runtime.client, settings.bedrock.embedding_model, ai_usage),
        audit,
    )
    conversations = ConversationsService(ConversationsRepository(core_sessions), policies)
    refund_requests_repository = RefundRequestsRepository(ops_sessions)
    refunds_repository = RefundsRepository(ops_sessions)
    refund_request_views = RefundRequestViews(refund_requests_repository, policies)
    decisions_repository = DecisionsRepository(ops_sessions)
    eval_candidates = EvalCandidatesRepository(ops_sessions)
    cases = CasesService(
        CasesRepository(ops_sessions),
        runs,
        refund_request_views,
        decisions_repository,
        ai_usage,
    )
    members = CoreBankingClient(core_banking_http)
    refund_rules = RefundRulesService(
        RefundFactsBuilder(session_factory(engines.core_agent), cases, members)
    )
    refund_requests = RefundRequestsService(
        UnitOfWork(session_factory(engines.ops_agent)),
        cases,
        refund_requests_repository,
        refund_request_views,
        refund_rules,
        policies,
        EvidenceChecker(typed_decisions, ai_usage),
        refunds_repository,
    )
    run_outcomes = RunOutcomes()
    facts_cache = RunFactsCache()
    tools = InvestigationTools(
        cases, refund_rules, policies, members, refund_requests, run_outcomes, facts_cache
    )
    run_events = RunEventsService(RunEventsStore(ops_sessions), run_events_listener)
    agent = build_agent(settings.agent, tools, checkpoints.saver)
    runner = AgentRunner(
        agent,
        runs,
        run_events,
        cases,
        ops_unit_of_work,
        run_outcomes,
        facts_cache,
        settings.agent.run_timeout_s,
        ai_usage,
        settings.agent.model,
    )
    investigation = InvestigationService(
        ops_unit_of_work, runs, cases, runner, run_events, guardrails, ai_usage
    )
    decisions = DecisionsService(
        ops_unit_of_work,
        idempotency,
        refund_request_views,
        policies,
        cases,
        audit,
        decisions_repository,
        refunds_repository,
        eval_candidates,
    )
    feedback_drafter = GoldenCaseDrafter.from_settings(settings.agent)
    return Container(
        conversations=conversations,
        cases=cases,
        intake=IntakeService(conversations, guardrails, screening, cases, investigation, ai_usage),
        investigation=investigation,
        policies=policies,
        run_events=run_events,
        decisions=decisions,
        accounts=AccountsService(AccountsRepository(core_sessions), policies),
        staff=StaffService(ops_unit_of_work, StaffRepository(ops_sessions), audit),
        eval_feedback=EvalFeedbackService(
            eval_candidates, cases, refund_request_views, feedback_drafter, ai_usage
        ),
        model_comparisons=ModelComparisonsService(ModelComparisonsRepository(ops_sessions)),
        resources=Resources(
            engines=engines,
            checkpoints=checkpoints,
            run_events_listener=run_events_listener,
            core_banking_http=core_banking_http,
            jev_http=jev_http,
            ai_runtime=ai_runtime,
            feedback_drafter=feedback_drafter,
        ),
    )


@dataclass
class WorkerContainer:
    """What the refund worker needs: two refund_worker connections and core banking."""

    engines: tuple[AsyncEngine, ...]
    core_banking_http: httpx.AsyncClient
    dispatcher: RefundDispatcher

    async def close(self) -> None:
        await self.core_banking_http.aclose()
        for engine in self.engines:
            await engine.dispose()


def build_worker_container(settings: WorkerSettings) -> WorkerContainer:
    core_engine = make_engine(str(settings.core_url), settings.statement_timeout_ms, settings.pool)
    ops_engine = make_engine(str(settings.ops_url), settings.statement_timeout_ms, settings.pool)
    core_sessions = session_factory(core_engine)
    ops_sessions = session_factory(ops_engine)
    ops_unit_of_work = UnitOfWork(ops_sessions)
    core_banking_http = httpx.AsyncClient(
        base_url=str(settings.core_banking_url), timeout=settings.core_banking_timeout_s
    )
    audit = AuditService()
    ai_usage = AiUsageService(AiUsageRepository(ops_sessions))
    # The worker calls only cases.move and conversations.reply. The other parts exist to build
    # those services; the worker role cannot use them, so a call to one fails in the database.
    policies = PoliciesService(
        ops_unit_of_work,
        ops_sessions,
        RuleSetsRepository(ops_sessions),
        DocumentsRepository(ops_sessions),
        EmbeddingsService(None, "", ai_usage),
        audit,
    )
    cases = CasesService(
        CasesRepository(ops_sessions),
        RunsRepository(ops_sessions),
        RefundRequestViews(RefundRequestsRepository(ops_sessions), policies),
        DecisionsRepository(ops_sessions),
        ai_usage,
    )
    dispatcher = RefundDispatcher(
        RefundsRepository(ops_sessions),
        ops_unit_of_work,
        CoreBankingClient(core_banking_http),
        cases,
        ConversationsService(ConversationsRepository(core_sessions), policies),
        audit,
    )
    return WorkerContainer(
        engines=(core_engine, ops_engine),
        core_banking_http=core_banking_http,
        dispatcher=dispatcher,
    )
