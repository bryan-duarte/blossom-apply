"""LangSmith tracing for the AI steps. The SDK reads LANGSMITH_* from the process environment;
when tracing is off, the decorators and these helpers do nothing. A raw member message never
goes into a trace: the traced steps keep only masked text, sizes and identifiers."""

from collections.abc import Mapping
from decimal import Decimal

from langsmith import get_current_run_tree
from langsmith.schemas import ExtractedUsageMetadata

from blossom.core.observability import current_context


def annotate(
    metadata: Mapping[str, object | None] | None = None,
    usage: ExtractedUsageMetadata | None = None,
) -> None:
    """Add the bound request, case and run ids, and the given values, to the current run."""
    run = get_current_run_tree()
    if run is None:
        return
    run.metadata.update(current_context())
    run.metadata.update(
        {key: value for key, value in (metadata or {}).items() if value is not None}
    )
    if usage:
        run.set(usage_metadata=usage)


def usage_of(
    cost_usd: Decimal | None,
    input_tokens: int | None = None,
    output_tokens: int | None = None,
) -> ExtractedUsageMetadata:
    usage: ExtractedUsageMetadata = {}
    if input_tokens is not None:
        usage["input_tokens"] = input_tokens
    if output_tokens is not None:
        usage["output_tokens"] = output_tokens
    if input_tokens is not None or output_tokens is not None:
        usage["total_tokens"] = (input_tokens or 0) + (output_tokens or 0)
    if cost_usd is not None:
        usage["total_cost"] = float(cost_usd)
    return usage
