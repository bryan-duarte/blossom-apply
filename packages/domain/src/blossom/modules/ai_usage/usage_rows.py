from decimal import Decimal
from uuid import UUID

from blossom.modules.ai_usage.catalog import GUARDRAIL_MODEL
from blossom.modules.ai_usage.contract import AiProvider, AiStep, CostSource, NewAiUsage
from blossom.modules.ai_usage.pricing import TokenCounts, price_call
from blossom.modules.guardrails.contract import GuardrailVerdict


def _cost_source(cost_usd: Decimal | None, known: CostSource) -> CostSource:
    return CostSource.UNKNOWN if cost_usd is None else known


def guardrail_usage(case_id: UUID, step: AiStep, verdict: GuardrailVerdict) -> NewAiUsage:
    return NewAiUsage(
        case_id=case_id,
        step=step,
        provider=AiProvider.AWS_BEDROCK,
        model=GUARDRAIL_MODEL,
        billed_units=verdict.text_units,
        latency_ms=verdict.latency_ms,
        cost_usd=verdict.cost_usd,
        cost_source=_cost_source(verdict.cost_usd, CostSource.PRICE_TABLE),
    )


def jev_usage(
    case_id: UUID,
    step: AiStep,
    served_model: str,
    cost_usd: Decimal | None,
    latency_ms: int,
    run_id: UUID | None = None,
) -> NewAiUsage:
    return NewAiUsage(
        case_id=case_id,
        run_id=run_id,
        step=step,
        provider=AiProvider.OPENROUTER,
        model=served_model,
        latency_ms=latency_ms,
        cost_usd=cost_usd,
        cost_source=_cost_source(cost_usd, CostSource.PROVIDER_REPORTED),
    )


def embedding_usage(
    case_id: UUID,
    run_id: UUID | None,
    model: str,
    input_tokens: int,
    latency_ms: int,
    cost_usd: Decimal | None,
) -> NewAiUsage:
    return NewAiUsage(
        case_id=case_id,
        run_id=run_id,
        step=AiStep.POLICY_SEARCH,
        provider=AiProvider.AWS_BEDROCK,
        model=model,
        input_tokens=input_tokens,
        latency_ms=latency_ms,
        cost_usd=cost_usd,
        cost_source=_cost_source(cost_usd, CostSource.PRICE_TABLE),
    )


def anthropic_usage(
    case_id: UUID, step: AiStep, model: str, tokens: TokenCounts, latency_ms: int
) -> NewAiUsage:
    cost_usd = price_call(model, tokens)
    return NewAiUsage(
        case_id=case_id,
        step=step,
        provider=AiProvider.ANTHROPIC,
        model=model,
        input_tokens=tokens.prompt,
        output_tokens=tokens.output,
        cache_read_tokens=tokens.cache_read,
        cache_write_tokens=tokens.cache_write,
        latency_ms=latency_ms,
        cost_usd=cost_usd,
        cost_source=_cost_source(cost_usd, CostSource.PRICE_TABLE),
    )
