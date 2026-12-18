from typing import ClassVar

from pydantic.dataclasses import dataclass

from blossom.core.decision_questions import NoulQuestion, Question
from blossom.prompts.prompt_dataclass_base import QuestionsPromptBase

ANSWER_MATCHES = "answer_matches_reference"

POLICY_ANSWER_JUDGE_QUESTIONS: dict[str, Question] = {
    ANSWER_MATCHES: NoulQuestion(
        prompt="Does the assistant's answer contain every fact of the reference answer?",
        instructions=(
            "Answer yes when each fact of the reference answer is in the assistant's answer, "
            "in any words or language. Extra details about the member's case or about where "
            "the fact comes from are fine. Answer no when a fact is missing or different, or "
            "when the answer states a rule or a number that disagrees with the reference."
        ),
    ),
}


@dataclass(frozen=True, slots=True)
class PolicyAnswerJudgePrompt(QuestionsPromptBase):
    """Jev judges the answer of the agent to a staff question about the knowledge base."""

    version: ClassVar[int] = 2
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
