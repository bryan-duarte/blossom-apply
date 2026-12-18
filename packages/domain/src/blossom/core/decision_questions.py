from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class NoulQuestion(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: Literal["noul"] = "noul"
    prompt: str
    instructions: str = Field(min_length=1)


class ChoiceQuestion(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: Literal["choice"] = "choice"
    prompt: str
    # Option name to a short description. Jev answers with one option name.
    criteria: dict[str, str] = Field(min_length=2)


Question = NoulQuestion | ChoiceQuestion


class ChoiceAnswer(BaseModel):
    model_config = ConfigDict(frozen=True)

    choice: str
    probability: float = Field(ge=0.0, le=1.0)


class DecisionAnswers(BaseModel):
    model_config = ConfigDict(frozen=True)

    noul: dict[str, float] = {}
    choices: dict[str, ChoiceAnswer] = {}
    served_model: str | None = None
    cost_usd: Decimal | None = None
    latency_ms: int = 0

    def probability(self, key: str, default: float) -> float:
        return self.noul.get(key, default)

    def choice(self, key: str) -> ChoiceAnswer | None:
        return self.choices.get(key)


JevPayload = dict[str, Any]
