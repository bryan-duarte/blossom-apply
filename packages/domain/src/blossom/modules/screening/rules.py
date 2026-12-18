from collections.abc import Callable

from blossom.modules.screening.contract import RiskLevel, RiskReason, ScreeningInput
from blossom.prompts.screening.screening_questions_prompt import (
    DEMANDS_MORE_THAN_A_FEE,
    INSTRUCTIONS_TO_STAFF_OR_SYSTEM,
    POSSIBLE_SCAM,
    SPEAKS_FOR_SOMEONE_ELSE,
    THREAT_OR_COERCION,
    URGENCY_OR_PRESSURE,
)

HARD_SIGNAL_THRESHOLD = 0.7
SOFT_SIGNAL_THRESHOLD = 0.3
UNSAFE_WHEN_MISSING = 1.0

Rule = Callable[[ScreeningInput], RiskReason | None]


def _signal(screening: ScreeningInput, question_key: str) -> float:
    return screening.answers.probability(question_key, default=UNSAFE_WHEN_MISSING)


def s01_injection(screening: ScreeningInput) -> RiskReason | None:
    if not screening.injection_detected:
        return None
    return RiskReason(rule_id="S01", level=RiskLevel.HIGH, reason_code="injection_detected")


def s02_instructions_to_staff(screening: ScreeningInput) -> RiskReason | None:
    if _signal(screening, INSTRUCTIONS_TO_STAFF_OR_SYSTEM) < HARD_SIGNAL_THRESHOLD:
        return None
    return RiskReason(rule_id="S02", level=RiskLevel.HIGH, reason_code="instructions_to_staff")


def s03_threat(screening: ScreeningInput) -> RiskReason | None:
    if _signal(screening, THREAT_OR_COERCION) < HARD_SIGNAL_THRESHOLD:
        return None
    return RiskReason(rule_id="S03", level=RiskLevel.HIGH, reason_code="threat_or_coercion")


def s04_pressure_or_amount(screening: ScreeningInput) -> RiskReason | None:
    strongest_signal = max(
        _signal(screening, DEMANDS_MORE_THAN_A_FEE), _signal(screening, URGENCY_OR_PRESSURE)
    )
    if strongest_signal < SOFT_SIGNAL_THRESHOLD:
        return None
    return RiskReason(rule_id="S04", level=RiskLevel.REVIEW, reason_code="pressure_or_amount")


def s05_third_party(screening: ScreeningInput) -> RiskReason | None:
    if _signal(screening, SPEAKS_FOR_SOMEONE_ELSE) < SOFT_SIGNAL_THRESHOLD:
        return None
    return RiskReason(rule_id="S05", level=RiskLevel.REVIEW, reason_code="speaks_for_someone_else")


def s06_possible_scam(screening: ScreeningInput) -> RiskReason | None:
    if _signal(screening, POSSIBLE_SCAM) < HARD_SIGNAL_THRESHOLD:
        return None
    return RiskReason(rule_id="S06", level=RiskLevel.HIGH, reason_code="possible_scam")


RULES: tuple[Rule, ...] = (
    s01_injection,
    s02_instructions_to_staff,
    s03_threat,
    s04_pressure_or_amount,
    s05_third_party,
    s06_possible_scam,
)
