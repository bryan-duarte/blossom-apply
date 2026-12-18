from collections import Counter
from pathlib import Path

from pydantic import ValidationError

from blossom.evals.errors import DatasetError
from blossom.modules.eval_feedback.contract import AUTHORED_CATEGORIES, GoldenCase, GoldenCategory

GOLDEN_DIRECTORY = Path(__file__).resolve().parents[3] / "golden"
FEEDBACK_FILE = GOLDEN_DIRECTORY / "feedback.jsonl"
MIN_CASES_PER_AUTHORED_CATEGORY = 6
MIN_SPANISH_SHARE = 0.3


def load_dataset(directory: Path = GOLDEN_DIRECTORY) -> list[GoldenCase]:
    cases: list[GoldenCase] = []
    for path in sorted(directory.glob("*.jsonl")):
        cases.extend(_load_file(path))
    duplicate_ids = [
        case_id for case_id, count in Counter(c.case_id for c in cases).items() if count > 1
    ]
    if duplicate_ids:
        raise DatasetError(f"duplicate case ids: {sorted(duplicate_ids)}")
    return cases


def _load_file(path: Path) -> list[GoldenCase]:
    cases: list[GoldenCase] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            cases.append(GoldenCase.model_validate_json(line))
        except ValidationError as exc:
            raise DatasetError(f"{path.name}:{line_number}: {exc}") from exc
    return cases


def count_by_category(cases: list[GoldenCase]) -> dict[GoldenCategory, int]:
    return dict(sorted(Counter(case.category for case in cases).items()))


def balance_problems(cases: list[GoldenCase]) -> list[str]:
    counts = count_by_category(cases)
    problems = [
        f"{category} has {counts.get(category, 0)} cases; it needs "
        f"{MIN_CASES_PER_AUTHORED_CATEGORY} or more"
        for category in sorted(AUTHORED_CATEGORIES)
        if counts.get(category, 0) < MIN_CASES_PER_AUTHORED_CATEGORY
    ]
    spanish_share = sum(case.language == "es" for case in cases) / len(cases) if cases else 0.0
    if spanish_share < MIN_SPANISH_SHARE:
        problems.append(
            f"{spanish_share:.0%} of the cases are in Spanish; the set needs "
            f"{MIN_SPANISH_SHARE:.0%} or more"
        )
    return problems
