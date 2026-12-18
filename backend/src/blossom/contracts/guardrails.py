from typing import Literal

from pydantic import BaseModel, ConfigDict


class PiiFinding(BaseModel):
    model_config = ConfigDict(frozen=True)

    entity_type: str
    count: int


class GuardrailVerdict(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: Literal["checked", "unavailable"]
    injection_detected: bool = False
    masked_text: str | None = None
    pii: list[PiiFinding] = []

    @classmethod
    def unavailable(cls) -> "GuardrailVerdict":
        return cls(status="unavailable")
