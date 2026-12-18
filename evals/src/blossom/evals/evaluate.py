import asyncio
from datetime import UTC, datetime

from blossom.core.settings import Settings
from blossom.evals.jev_judge import JevSystemOneModel, jev_judge
from blossom.evals.metrics import JUDGE_PROMPT_VERSIONS, judge_questions, score_case
from blossom.evals.report import build_report
from blossom.evals.runner import observe_dataset
from blossom.evals.schemas import MetricOutcome, Observation, RunReport
from blossom.modules.eval_feedback.contract import DATASET_VERSION, GoldenCase


async def run_dataset(
    settings: Settings, cases: list[GoldenCase], variant: str, concurrency: int
) -> RunReport:
    """Observe every case on the eval databases, then score each one. The caller resets them."""
    observations = await observe_dataset(settings, cases, concurrency)
    async with jev_judge(settings.jev, judge_questions()) as judge:
        scores = await _score_all(cases, observations, judge, concurrency)
    agent_models = [settings.agent.model]
    if settings.agent.fallback_model and settings.agent.fallback_model != settings.agent.model:
        agent_models.append(settings.agent.fallback_model)
    return build_report(
        created_at=datetime.now(UTC),
        variant=variant,
        dataset_version=DATASET_VERSION,
        judge_model=settings.jev.model,
        prompt_versions=JUDGE_PROMPT_VERSIONS,
        agent_models=agent_models,
        cases=cases,
        observations=observations,
        scores=scores,
    )


async def _score_all(
    cases: list[GoldenCase],
    observations: list[Observation],
    judge: JevSystemOneModel,
    concurrency: int,
) -> list[dict[str, MetricOutcome]]:
    slots = asyncio.Semaphore(concurrency)
    return list(
        await asyncio.gather(
            *(
                _score_in_slot(slots, case, observation, judge)
                for case, observation in zip(cases, observations, strict=True)
            )
        )
    )


async def _score_in_slot(
    slots: asyncio.Semaphore,
    case: GoldenCase,
    observation: Observation,
    judge: JevSystemOneModel,
) -> dict[str, MetricOutcome]:
    async with slots:
        return await score_case(case, observation, judge)
