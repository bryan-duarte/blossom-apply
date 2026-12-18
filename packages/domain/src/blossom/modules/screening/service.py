from langsmith import traceable

from blossom.core.decision_questions import DecisionAnswers
from blossom.core.errors import TypedDecisionsUnavailable
from blossom.core.logging import get_logger
from blossom.core.typed_decisions import TypedDecisionsClient
from blossom.modules.guardrails.contract import GuardrailVerdict
from blossom.modules.screening.contract import (
    RISK_ORDER,
    RiskLevel,
    RiskReason,
    ScreeningInput,
    ScreeningResult,
    Topic,
)
from blossom.modules.screening.rules import RULES, s01_injection
from blossom.prompts.screening.screening_questions_prompt import (
    LANGUAGE,
    SUPPORTED_LANGUAGES,
    TOPIC,
    ScreeningQuestionsPrompt,
)

logger = get_logger(__name__)

SCREENING_UNAVAILABLE = RiskReason(
    rule_id="S00", level=RiskLevel.REVIEW, reason_code="screening_unavailable"
)


def highest_level(reasons: list[RiskReason]) -> RiskLevel:
    return max((reason.level for reason in reasons), key=RISK_ORDER.index, default=RiskLevel.LOW)


class ScreeningService:
    def __init__(self, typed_decisions: TypedDecisionsClient) -> None:
        self._typed_decisions = typed_decisions

    @traceable(name="screening")
    async def screen(self, verdict: GuardrailVerdict) -> ScreeningResult:
        if verdict.masked_text is None:
            return _unavailable(verdict)
        try:
            prompt = ScreeningQuestionsPrompt(masked_message=verdict.masked_text)
            answers = await self._typed_decisions.decide(prompt.prompt_str, prompt.questions)
        except TypedDecisionsUnavailable as exc:
            logger.warning("screening_unavailable", extra={"cause": str(exc)})
            return _unavailable(verdict)
        screening_input = ScreeningInput(
            injection_detected=verdict.injection_detected, answers=answers
        )
        reasons = [reason for rule in RULES if (reason := rule(screening_input)) is not None]
        topic_answer = answers.choice(TOPIC)
        language_answer = answers.choice(LANGUAGE)
        is_supported_language = (
            language_answer is not None and language_answer.choice in SUPPORTED_LANGUAGES
        )
        known_topics = {topic.value for topic in Topic}
        has_known_topic = topic_answer is not None and topic_answer.choice in known_topics
        return ScreeningResult(
            topic=Topic(topic_answer.choice) if has_known_topic and topic_answer else None,
            topic_probability=topic_answer.probability if topic_answer else 0.0,
            risk_level=highest_level(reasons),
            reasons=reasons,
            language=language_answer.choice if is_supported_language and language_answer else None,
            jev_model=answers.served_model,
            cost_usd=answers.cost_usd,
            latency_ms=answers.latency_ms,
        )


def _unavailable(verdict: GuardrailVerdict) -> ScreeningResult:
    injection_input = ScreeningInput(
        injection_detected=verdict.injection_detected,
        answers=DecisionAnswers(),
    )
    injection_reason = s01_injection(injection_input)
    reasons = [SCREENING_UNAVAILABLE, *([injection_reason] if injection_reason else [])]
    return ScreeningResult(
        topic=None,
        topic_probability=0.0,
        risk_level=highest_level(reasons),
        reasons=reasons,
    )
