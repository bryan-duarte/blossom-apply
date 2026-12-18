import statistics
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from blossom.evals.schemas import CaseResult, MetricOutcome, Observation, RunReport
from blossom.modules.ai_usage.contract import AiUsageLine
from blossom.modules.eval_feedback.contract import GoldenCase

REPORTS_DIRECTORY = Path(__file__).resolve().parents[3] / "reports"
PERCENT = 100


def build_report(
    *,
    created_at: datetime,
    variant: str,
    dataset_version: int,
    judge_model: str,
    prompt_versions: dict[str, int],
    agent_models: list[str],
    cases: list[GoldenCase],
    observations: list[Observation],
    scores: list[dict[str, MetricOutcome]],
) -> RunReport:
    results = [
        CaseResult(
            case_id=case.case_id,
            category=case.category,
            language=case.language,
            passed=bool(metrics) and all(outcome.passed for outcome in metrics.values()),
            metrics=metrics,
            cost_usd=observation.usage.total_cost_usd,
            latency_ms=observation.latency_ms,
        )
        for case, observation, metrics in zip(cases, observations, scores, strict=True)
    ]
    return RunReport(
        created_at=created_at,
        variant=variant,
        dataset_version=dataset_version,
        judge_model=judge_model,
        prompt_versions=prompt_versions,
        agent_models=agent_models,
        cases=results,
        pass_rate=_pass_rate(results),
        by_category=_pass_rate_by_category(results),
        cost_by_step=_cost_by_step([observation.usage.lines for observation in observations]),
        total_cost_usd=sum((result.cost_usd or Decimal(0) for result in results), Decimal(0)),
        latency_ms_p50=int(statistics.median(result.latency_ms for result in results))
        if results
        else 0,
    )


def _pass_rate(results: list[CaseResult]) -> float:
    return sum(result.passed for result in results) / len(results) if results else 0.0


def _pass_rate_by_category(results: list[CaseResult]) -> dict[str, float]:
    grouped: dict[str, list[CaseResult]] = defaultdict(list)
    for result in results:
        grouped[result.category].append(result)
    return {category: _pass_rate(grouped[category]) for category in sorted(grouped)}


def _cost_by_step(lines_per_case: list[list[AiUsageLine]]) -> list[AiUsageLine]:
    totals: dict[tuple[str, str, str], AiUsageLine] = {}
    for line in (line for lines in lines_per_case for line in lines):
        key = (line.step, line.provider, line.model_label)
        earlier = totals.get(key)
        totals[key] = line if earlier is None else _add_lines(earlier, line)
    return sorted(totals.values(), key=lambda line: (line.step, line.model_label))


def _add_lines(first: AiUsageLine, second: AiUsageLine) -> AiUsageLine:
    both_costs_known = first.cost_usd is not None and second.cost_usd is not None
    return first.model_copy(
        update={
            "calls": first.calls + second.calls,
            "input_tokens": first.input_tokens + second.input_tokens,
            "output_tokens": first.output_tokens + second.output_tokens,
            "cache_read_tokens": first.cache_read_tokens + second.cache_read_tokens,
            "cache_write_tokens": first.cache_write_tokens + second.cache_write_tokens,
            "latency_ms": first.latency_ms + second.latency_ms,
            "cost_usd": (first.cost_usd or Decimal(0)) + (second.cost_usd or Decimal(0))
            if both_costs_known
            else None,
            "fallback_used": first.fallback_used or second.fallback_used,
        }
    )


def write_report(report: RunReport, directory: Path = REPORTS_DIRECTORY) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{report.created_at:%Y-%m-%dT%H-%M-%S}-{report.variant}.json"
    path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    return path


def render_report(report: RunReport, threshold: float, path: Path) -> str:
    verdict = "PASS" if report.pass_rate >= threshold else "FAIL"
    rows = [
        f"blossom evals · dataset v{report.dataset_version} · {len(report.cases)} cases · "
        f"variant {report.variant} · judge {report.judge_model} · "
        + ", ".join(f"{name} v{version}" for name, version in report.prompt_versions.items()),
        f"{'category':<18} {'cases':>5} {'passed':>7} {'rate':>6}",
    ]
    for category, rate in report.by_category.items():
        in_category = [result for result in report.cases if result.category == category]
        passed = sum(result.passed for result in in_category)
        rows.append(f"{category:<18} {len(in_category):>5} {passed:>7} {rate * PERCENT:>5.0f}%")
    total_passed = sum(result.passed for result in report.cases)
    rows.append(
        f"{'overall':<18} {len(report.cases):>5} {total_passed:>7} "
        f"{report.pass_rate * PERCENT:>5.0f}%   threshold {threshold * PERCENT:.0f}%  {verdict}"
    )
    failures = [
        f"{result.case_id} ({', '.join(_failed_metrics(result))})"
        for result in report.cases
        if not result.passed
    ]
    if failures:
        rows.append("failed: " + "; ".join(failures))
    rows.append(
        f"report: {path}   cost ${report.total_cost_usd:.2f}   "
        f"time p50 {report.latency_ms_p50 / 1000:.0f}s"
    )
    return "\n".join(rows)


def _failed_metrics(result: CaseResult) -> list[str]:
    return [
        _failure_label(name, outcome)
        for name, outcome in result.metrics.items()
        if not outcome.passed
    ]


def _failure_label(name: str, outcome: MetricOutcome) -> str:
    if outcome.score is not None:
        return f"{name} {outcome.score:.2f}"
    return f"{name}: {outcome.reason}" if outcome.reason else name
