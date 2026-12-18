from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request

from blossom.api.actor import StaffActor
from blossom.api.deps import container_of
from blossom.api.rate_limit import SENSITIVE_RATE, limiter
from blossom.container import Container
from blossom.core.errors import InvalidInput
from blossom.modules.decisions.contract import DecisionCommand, DecisionResult

router = APIRouter(tags=["decisions"])

AppContainer = Annotated[Container, Depends(container_of)]


def idempotency_key(
    key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> str:
    if key is None:
        raise InvalidInput("idempotency_key_missing")
    try:
        return str(UUID(key))
    except ValueError as exc:
        raise InvalidInput("idempotency_key_invalid") from exc


@router.post("/cases/{case_id}/decision")
@limiter.limit(SENSITIVE_RATE)
async def decide(
    request: Request,
    case_id: UUID,
    command: DecisionCommand,
    actor: StaffActor,
    key: Annotated[str, Depends(idempotency_key)],
    container: AppContainer,
) -> DecisionResult:
    return await container.decisions.decide(actor, case_id, key, command)
