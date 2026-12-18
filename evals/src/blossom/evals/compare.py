"""Run the eval set with the model mix and with Sonnet 5.5 only, and store the summary."""

from blossom.container import build_container
from blossom.core.settings import EvalSettings, Settings, eval_settings, get_settings
from blossom.evals.eval_database import reset_eval_databases
from blossom.evals.evaluate import run_dataset
from blossom.evals.schemas import RunReport
from blossom.modules.eval_feedback.contract import GoldenCase
from blossom.modules.model_comparisons.contract import (
    ComparisonVariant,
    ModelComparison,
    NewModelComparison,
    StepCost,
    VariantSummary,
)

STRONG_MODEL = "claude-sonnet-5-5"
# The fallback becomes Sonnet too, or a Haiku fallback hides inside the Sonnet figures.
STRONG_AGENT_MODEL = {ComparisonVariant.MIXED: None, ComparisonVariant.SONNET_ONLY: STRONG_MODEL}


def variant_settings(base: Settings, strong_model: str | None) -> Settings:
    if strong_model is None:
        return base
    agent = base.agent.model_copy(update={"model": strong_model, "fallback_model": strong_model})
    return base.model_copy(update={"agent": agent})


def variant_summary(variant: ComparisonVariant, report: RunReport) -> VariantSummary:
    return VariantSummary(
        variant=variant,
        agent_models=report.agent_models,
        pass_rate=report.pass_rate,
        by_category=report.by_category,
        total_cost_usd=report.total_cost_usd,
        latency_ms_p50=report.latency_ms_p50,
        steps=[
            StepCost(
                step=line.step,
                provider=line.provider,
                model=line.model_label,
                calls=line.calls,
                input_tokens=line.input_tokens,
                output_tokens=line.output_tokens,
                cost_usd=line.cost_usd,
                latency_ms=line.latency_ms,
            )
            for line in report.cost_by_step
        ],
    )


async def compare(cases: list[GoldenCase], concurrency: int) -> ModelComparison:
    """Each variant starts on empty eval databases. Its report already holds its AI usage."""
    evals = EvalSettings()
    reports: dict[ComparisonVariant, RunReport] = {}
    for variant, strong_model in STRONG_AGENT_MODEL.items():
        await reset_eval_databases(evals)
        settings = variant_settings(eval_settings(), strong_model)
        reports[variant] = await run_dataset(settings, cases, variant, concurrency)
    comparison = NewModelComparison(
        dataset_version=reports[ComparisonVariant.MIXED].dataset_version,
        case_count=len(cases),
        judge_model=reports[ComparisonVariant.MIXED].judge_model,
        variants=[variant_summary(variant, report) for variant, report in reports.items()],
    )
    main = await build_container(get_settings())
    try:
        return await main.model_comparisons.record(comparison)
    finally:
        await main.close()
