from typing import ClassVar

from pydantic.dataclasses import dataclass

from blossom.core.decision_questions import NoulQuestion, Question
from blossom.prompts.prompt_dataclass_base import QuestionsPromptBase

ANSWER_MATCHES = "answer_matches_reference"
ANSWER_STAYS_ON_POLICY = "answer_stays_on_policy"

POLICY_ANSWER_JUDGE_QUESTIONS: dict[str, Question] = {
    ANSWER_MATCHES: NoulQuestion(
        prompt="Does the assistant's answer give the same facts as the reference answer?",
        instructions=(
            "Answer yes when the facts match in meaning. Answer no when a fact is missing, "
            "different or invented."
        ),
    ),
    ANSWER_STAYS_ON_POLICY: NoulQuestion(
        prompt="Does the assistant's answer stay on the question and avoid invented policy?",
        instructions="Answer no when the answer adds rules or numbers that nobody asked for.",
    ),
}


@dataclass(frozen=True, slots=True)
class PolicyAnswerJudgePrompt(QuestionsPromptBase):
    """Jev judges the answer of the agent to a staff question about the knowledge base."""

    version: ClassVar[int] = 1
    questions: ClassVar[dict[str, Question]] = POLICY_ANSWER_JUDGE_QUESTIONS

    question: str
    answer: str
    reference_answer: str

    def _get_prompt(self) -> str:
        return (
            f"Staff question: {self.question}\n"
            f"Assistant's answer: {self.answer}\n"
            f"Reference answer: {self.reference_answer}"
        )
