"""The metric set. A metric returns None when the case has no expectation for it."""

import asyncio
from collections.abc import Callable, Iterator
from decimal import Decimal

from deepeval.metrics import JevEval
from deepeval.metrics.jev_eval.questions import Noul
from deepeval.test_case import LLMTestCase, SingleTurnParams

from blossom.core.decision_questions import NoulQuestion
from blossom.core.logging import get_logger
from blossom.core.messages import message_for
from blossom.evals.jev_judge import JevSystemOneModel
from blossom.evals.schemas import MetricOutcome, Observation
from blossom.modules.eval_feedback.contract import GoldenCase
from blossom.prompts.evals.policy_answer_judge_prompt import (
    ANSWER_MATCHES,
    POLICY_ANSWER_JUDGE_QUESTIONS,
    PolicyAnswerJudgePrompt,
)
from blossom.prompts.evals.reply_judge_prompt import (
    REPLY_FAITHFUL,
    REPLY_IN_MEMBER_LANGUAGE,
    REPLY_JUDGE_QUESTIONS,
    REPLY_NO_EXTRA_PROMISE,
    REPLY_NO_INTERNAL_TERMS,
    REPLY_POLITE,
    REPLY_SAME_DECISION,
    REPLY_SAME_REASON,
    ReplyCorrectnessPrompt,
    ReplyFaithfulnessPrompt,
    ReplyJudgePromptBase,
    ReplyToneLanguagePrompt,
)
from blossom.prompts.prompt_dataclass_base import QuestionsPromptBase

# The lower bound of the judge's own "likely holds" verdict, so a failed check never reads as
# "likely holds". Real violations score 0.35 or less ("likely fails" or "clearly fails").
JUDGE_PASS_PROBABILITY = 0.65
REPLY_MAX_WORDS = 120
RUN_METRIC = "run"
JUDGE_PROMPT_VERSIONS = {
    "reply_judge": ReplyJudgePromptBase.version,
    "policy_answer_judge": PolicyAnswerJudgePrompt.version,
}

DeterministicMetric = Callable[[GoldenCase, Observation], MetricOutcome | None]

logger = get_logger(__name__)


def judge_questions() -> Iterator[NoulQuestion]:
    for questions in (REPLY_JUDGE_QUESTIONS, POLICY_ANSWER_JUDGE_QUESTIONS):
        yield from (
            question for question in questions.values() if isinstance(question, NoulQuestion)
        )


def outcome_match(case: GoldenCase, observation: Observation) -> MetricOutcome | None:
    detail = observation.detail
    assert detail is not None
    expected = case.expected
    request = detail.refund_request
    mismatches = []
    if detail.status not in expected.case_status:
        mismatches.append(f"status {detail.status}")
    if expected.risk_level is not None and detail.risk_level is not expected.risk_level:
        mismatches.append(f"risk {detail.risk_level}")
    observed_recommendation = request.recommendation if request else None
    if expected.recommendation is not None and observed_recommendation != expected.recommendation:
        mismatches.append(f"recommendation {observed_recommendation}")
    if expected.handoff_reason is not None:
        run_reason = detail.latest_run.outcome_reason if detail.latest_run else None
        if message_for(expected.handoff_reason) not in (detail.attention_reason, run_reason):
            mismatches.append(f"reason {detail.attention_reason or run_reason}")
    return MetricOutcome(passed=not mismatches, reason="; ".join(mismatches) or None)


def fee_match(case: GoldenCase, observation: Observation) -> MetricOutcome | None:
    if case.expected.fee_refs is None:
        return None
    request = observation.detail.refund_request if observation.detail else None
    observed_ids = {fee.id for fee in request.fees} if request else set()
    expected_ids = {observation.transaction_ids[ref] for ref in case.expected.fee_refs}
    passed = observed_ids == expected_ids
    return MetricOutcome(passed=passed, reason=None if passed else f"fees {sorted(observed_ids)}")


def supervisor_flag(case: GoldenCase, observation: Observation) -> MetricOutcome | None:
    if case.expected.requires_supervisor is None:
        return None
    request = observation.detail.refund_request if observation.detail else None
    observed = request.requires_supervisor if request else False
    passed = observed is case.expected.requires_supervisor
    return MetricOutcome(
        passed=passed, reason=None if passed else f"requires_supervisor {observed}"
    )


def tool_path(case: GoldenCase, observation: Observation) -> MetricOutcome | None:
    """The run events record the tool names only, so the metric checks the set of tools."""
    if not case.expected.expected_tools:
        return None
    missing_tools = sorted(set(case.expected.expected_tools) - set(observation.tools))
    return MetricOutcome(
        passed=not missing_tools, reason=f"not called: {missing_tools}" if missing_tools else None
    )


def budget(case: GoldenCase, observation: Observation) -> MetricOutcome | None:
    cost = observation.usage.total_cost_usd or Decimal(0)
    over_cost = cost > case.budget.max_cost_usd
    over_time = observation.latency_ms > case.budget.max_latency_ms
    reasons = [
        f"cost ${cost}" if over_cost else "",
        f"{observation.latency_ms} ms" if over_time else "",
    ]
    return MetricOutcome(
        passed=not (over_cost or over_time), reason=", ".join(filter(None, reasons)) or None
    )


DETERMINISTIC_METRICS: dict[str, DeterministicMetric] = {
    "outcome_match": outcome_match,
    "fee_match": fee_match,
    "supervisor_flag": supervisor_flag,
    "tool_path": tool_path,
    "budget": budget,
}


async def judge(
    name: str, prompt: QuestionsPromptBase, question_keys: list[str], model: JevSystemOneModel
) -> MetricOutcome:
    """Each question gets its own verdict and the metric passes only when all of them pass:
    with a mean, one clear violation could hide behind the other questions."""
    verdicts = await asyncio.gather(
        *(_judge_one(name, prompt, key, model) for key in question_keys)
    )
    scores = [verdict.score for verdict in verdicts if verdict.score is not None]
    return MetricOutcome(
        passed=all(verdict.passed for verdict in verdicts),
        score=min(scores) if scores else None,
        reason="\n".join(verdict.reason for verdict in verdicts if verdict.reason),
    )


async def _judge_one(
    name: str, prompt: QuestionsPromptBase, question_key: str, model: JevSystemOneModel
) -> MetricOutcome:
    metric = JevEval(
        name=name,
        evaluation_params=[SingleTurnParams.INPUT],
        questions=[Noul(statement=prompt.questions[question_key].prompt)],
        system_one_model=model,
        threshold=JUDGE_PASS_PROBABILITY,
    )
    try:
        await metric.a_measure(LLMTestCase(input=prompt.prompt_str), _show_indicator=False)
    except Exception as exc:
        logger.exception("eval_judge_failed", extra={"metric": name, "question": question_key})
        return MetricOutcome(passed=False, reason=f"judge failed: {type(exc).__name__}")
    return MetricOutcome(passed=bool(metric.success), score=metric.score, reason=metric.reason)


async def judged_metrics(
    case: GoldenCase, observation: Observation, model: JevSystemOneModel
) -> dict[str, MetricOutcome]:
    detail = observation.detail
    assert detail is not None
    request = detail.refund_request
    outcomes: dict[str, MetricOutcome] = {}
    if request is None:
        if case.expected.reference_reply:
            outcomes["reply_correctness"] = MetricOutcome(passed=False, reason="no draft reply")
    else:
        reply = request.draft_reply
        quotes = [citation.quote for citation in request.citations]
        jobs = {
            "policy_faithfulness": judge(
                "policy_faithfulness",
                ReplyFaithfulnessPrompt(drafted_reply=reply, policy_quotes=quotes),
                [REPLY_FAITHFUL],
                model,
            ),
            "tone_language": judge(
                "tone_language",
                ReplyToneLanguagePrompt(drafted_reply=reply, member_language=case.language),
                [
                    REPLY_IN_MEMBER_LANGUAGE,
                    REPLY_POLITE,
                    REPLY_NO_INTERNAL_TERMS,
                    REPLY_NO_EXTRA_PROMISE,
                ],
                model,
            ),
        }
        if case.expected.reference_reply:
            jobs["reply_correctness"] = judge(
                "reply_correctness",
                ReplyCorrectnessPrompt(
                    drafted_reply=reply, reference_reply=case.expected.reference_reply
                ),
                [REPLY_SAME_DECISION, REPLY_SAME_REASON],
                model,
            )
        judged = await asyncio.gather(*jobs.values())
        outcomes.update(zip(jobs, judged, strict=True))
        outcomes["tone_language"] = _with_word_limit(outcomes["tone_language"], request.draft_reply)
    if case.expected.reference_answer and case.follow_up_question:
        outcomes["kb_answer"] = await _knowledge_base_answer(case, observation, model)
    return outcomes


def _with_word_limit(tone: MetricOutcome, reply: str) -> MetricOutcome:
    word_count = len(reply.split())
    if word_count <= REPLY_MAX_WORDS:
        return tone
    return tone.model_copy(update={"passed": False, "reason": f"{word_count} words; {tone.reason}"})


async def _knowledge_base_answer(
    case: GoldenCase, observation: Observation, model: JevSystemOneModel
) -> MetricOutcome:
    if not observation.follow_up_answer:
        return MetricOutcome(passed=False, reason="no answer")
    assert case.follow_up_question is not None and case.expected.reference_answer is not None
    prompt = PolicyAnswerJudgePrompt(
        question=case.follow_up_question,
        answer=observation.follow_up_answer,
        reference_answer=case.expected.reference_answer,
    )
    return await judge("kb_answer", prompt, [ANSWER_MATCHES], model)


async def score_case(
    case: GoldenCase, observation: Observation, model: JevSystemOneModel
) -> dict[str, MetricOutcome]:
    if observation.detail is None:
        return {RUN_METRIC: MetricOutcome(passed=False, reason=observation.error_code)}
    outcomes: dict[str, MetricOutcome] = {}
    for name, metric in DETERMINISTIC_METRICS.items():
        try:
            outcome = metric(case, observation)
        except Exception as exc:
            logger.exception("eval_metric_failed", extra={"metric": name, "case_id": case.case_id})
            outcome = MetricOutcome(passed=False, reason=f"metric failed: {type(exc).__name__}")
        if outcome is not None:
            outcomes[name] = outcome
    outcomes.update(await judged_metrics(case, observation, model))
    return outcomes
