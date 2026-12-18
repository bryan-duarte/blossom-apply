from collections.abc import AsyncIterator, Iterable
from contextlib import asynccontextmanager
from typing import Any

import httpx
from deepeval.models import DeepEvalBaseSystemOneModel
from deepeval.models.system_one.schema import NoulAnswer, SystemOneAnswers, SystemOneQuestion
from deepeval.models.system_one.schema import NoulQuestion as DeepEvalNoul

from blossom.core.decision_questions import NoulQuestion
from blossom.core.settings import JevSettings
from blossom.core.typed_decisions import TypedDecisionsClient
from blossom.evals.errors import UnsupportedJudgeQuestion

DEFAULT_INSTRUCTIONS = "Answer yes only if the text clearly supports the statement."
NO_ANSWER_PROBABILITY = 0.0


class JevSystemOneModel(DeepEvalBaseSystemOneModel):
    """Jev through OpenRouter as the DeepEval System One judge.

    DeepEval sends each question as a bare statement, so the judge looks up the instructions
    that the blossom prompt gave the same statement.
    """

    def __init__(
        self,
        client: TypedDecisionsClient,
        model_name: str,
        known_questions: Iterable[NoulQuestion],
    ) -> None:
        self._client = client
        self._model_name = model_name
        self._instructions = {
            question.prompt: question.instructions for question in known_questions
        }
        super().__init__(model_name)

    def load_model(self, *args: Any, **kwargs: Any) -> TypedDecisionsClient:
        return self._client

    def get_model_name(self, *args: Any, **kwargs: Any) -> str:
        return self._model_name

    def decide(
        self, state: Any, questions: dict[str, SystemOneQuestion]
    ) -> tuple[SystemOneAnswers, float | None]:
        raise NotImplementedError("the evals measure asynchronously; use a_decide")

    async def a_decide(
        self, state: Any, questions: dict[str, SystemOneQuestion]
    ) -> tuple[SystemOneAnswers, float | None]:
        asked = {key: self._as_blossom_question(question) for key, question in questions.items()}
        answers = await self._client.decide(_state_text(state), dict(asked))
        nouls = {
            key: NoulAnswer(probability=answers.probability(key, default=NO_ANSWER_PROBABILITY))
            for key in asked
        }
        cost = float(answers.cost_usd) if answers.cost_usd is not None else None
        return SystemOneAnswers(nouls=nouls), cost

    def _as_blossom_question(self, question: SystemOneQuestion) -> NoulQuestion:
        if not isinstance(question, DeepEvalNoul):
            raise UnsupportedJudgeQuestion(type(question).__name__)
        statement = str(question.instructions)
        return NoulQuestion(
            prompt=statement, instructions=self._instructions.get(statement, DEFAULT_INSTRUCTIONS)
        )


def _state_text(state: Any) -> str:
    """JevEval wraps the judged text as {"test_case": {"input": text}}; Jev gets the text."""
    test_case = state.get("test_case", {}) if isinstance(state, dict) else {}
    judged_text = test_case.get("input") if isinstance(test_case, dict) else None
    return str(judged_text) if judged_text is not None else str(state)


@asynccontextmanager
async def jev_judge(
    settings: JevSettings, known_questions: Iterable[NoulQuestion]
) -> AsyncIterator[JevSystemOneModel]:
    api_key = settings.api_key.get_secret_value() if settings.api_key else None
    async with httpx.AsyncClient(base_url=str(settings.base_url)) as http:
        client = TypedDecisionsClient(http, api_key, settings.model, settings.timeout_s)
        yield JevSystemOneModel(client, settings.model, known_questions)
