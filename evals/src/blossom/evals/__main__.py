import argparse
import asyncio
import sys

from blossom.container import Container, build_container
from blossom.core.errors import DomainError
from blossom.core.logging import configure_logging
from blossom.core.messages import message_for
from blossom.core.settings import EvalSettings, eval_settings, get_settings
from blossom.evals import candidates as candidate_review
from blossom.evals.compare import compare
from blossom.evals.dataset import (
    FEEDBACK_FILE,
    balance_problems,
    count_by_category,
    load_dataset,
)
from blossom.evals.errors import DatasetError
from blossom.evals.eval_database import reset_eval_databases
from blossom.evals.evaluate import run_dataset
from blossom.evals.report import render_report, write_report
from blossom.evals.schemas import RunReport
from blossom.modules.eval_feedback.contract import GoldenCase, GoldenCategory, Verdict

EXIT_FAILED = 1
DEFAULT_CONCURRENCY = 4
CURRENT_MIX = "mixed"
RUN_LOG_LEVEL = "WARNING"


def validate(_: argparse.Namespace) -> int:
    try:
        cases = load_dataset()
    except DatasetError as exc:
        print(f"invalid dataset: {exc}", file=sys.stderr)
        return EXIT_FAILED
    for category, count in count_by_category(cases).items():
        print(f"{category:<18} {count:>3}")
    print(f"{'total':<18} {len(cases):>3}")
    problems = balance_problems(cases)
    for problem in problems:
        print(f"unbalanced: {problem}", file=sys.stderr)
    return EXIT_FAILED if problems else 0


def selected_cases(arguments: argparse.Namespace) -> list[GoldenCase]:
    cases = load_dataset()
    if arguments.category:
        cases = [case for case in cases if case.category in arguments.category]
    return cases[: arguments.cases] if arguments.cases else cases


async def reset_and_run(
    evals: EvalSettings, cases: list[GoldenCase], concurrency: int
) -> RunReport:
    await reset_eval_databases(evals)
    return await run_dataset(eval_settings(), cases, CURRENT_MIX, concurrency)


def run(arguments: argparse.Namespace) -> int:
    configure_logging(RUN_LOG_LEVEL)
    evals = EvalSettings()
    threshold = arguments.threshold if arguments.threshold is not None else evals.pass_threshold
    cases = selected_cases(arguments)
    report = asyncio.run(reset_and_run(evals, cases, arguments.concurrency))
    path = write_report(report)
    print(render_report(report, threshold, path))
    return 0 if report.pass_rate >= threshold else EXIT_FAILED


def compare_models(arguments: argparse.Namespace) -> int:
    configure_logging(RUN_LOG_LEVEL)
    comparison = asyncio.run(compare(selected_cases(arguments), arguments.concurrency))
    print(f"stored comparison {comparison.id} of {comparison.case_count} cases")
    for variant in comparison.variants:
        print(
            f"{variant.variant:<12} pass {variant.pass_rate:>4.0%}   "
            f"cost ${variant.total_cost_usd:.2f}   p50 {variant.latency_ms_p50 / 1000:.0f}s"
        )
    return 0


async def review_candidates(arguments: argparse.Namespace) -> list[str]:
    container = await build_container(get_settings())
    try:
        return await _candidate_action(container, arguments)
    finally:
        await container.close()


async def _candidate_action(container: Container, arguments: argparse.Namespace) -> list[str]:
    action = arguments.candidate_action
    if action == "list":
        return await candidate_review.list_pending(container)
    if action == "export":
        exported = await candidate_review.export(container)
        return [f"exported {exported} new cases to {FEEDBACK_FILE}"]
    verdict = Verdict(action)
    line = await candidate_review.resolve(
        container, arguments.staff_id, arguments.candidate_id, verdict
    )
    return [line]


def candidates(arguments: argparse.Namespace) -> int:
    configure_logging(RUN_LOG_LEVEL)
    try:
        lines = asyncio.run(review_candidates(arguments))
    except DomainError as exc:
        print(message_for(exc.code), file=sys.stderr)
        return EXIT_FAILED
    print("\n".join(lines) or "no candidates wait for a review")
    return 0


def add_selection_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--category", action="append", choices=[c.value for c in GoldenCategory])
    parser.add_argument("--cases", type=int, help="run only the first N cases")
    parser.add_argument("--concurrency", type=int, default=DEFAULT_CONCURRENCY)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="blossom-evals", description="Blossom refund evals")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("validate", help="check the golden files; no paid call").set_defaults(
        handler=validate
    )
    run_parser = commands.add_parser("run", help="paid: run the golden cases and score them")
    add_selection_arguments(run_parser)
    run_parser.add_argument("--threshold", type=float, help="pass rate to reach, 0 to 1")
    run_parser.set_defaults(handler=run)
    compare_parser = commands.add_parser(
        "compare", help="paid: run the cases with the model mix and Sonnet only; store the result"
    )
    add_selection_arguments(compare_parser)
    compare_parser.set_defaults(handler=compare_models)
    candidate_review.add_candidate_commands(commands)
    commands.choices["candidates"].set_defaults(handler=candidates)
    return parser


def main() -> None:
    arguments = build_parser().parse_args()
    sys.exit(arguments.handler(arguments))


if __name__ == "__main__":
    main()
