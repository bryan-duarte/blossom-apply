import time
from collections.abc import AsyncIterator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request
from fastapi.sse import EventSourceResponse, ServerSentEvent

from blossom.api.actor import StaffActor, require_staff_stream
from blossom.api.deps import container_of
from blossom.api.rate_limit import SENSITIVE_RATE, limiter
from blossom.api.session import EventsTicket, issue_events_ticket
from blossom.container import Container
from blossom.core.settings import get_demo_settings
from blossom.modules.investigation.contract import AgentExchange, AgentQuestion, RunAccepted

router = APIRouter(tags=["runs"])
# The event stream signs in with its ticket, so it sits outside the session-checked routers.
stream_router = APIRouter(tags=["runs"])

FOLLOW_UP_RATE = "20/minute"

AppContainer = Annotated[Container, Depends(container_of)]


@router.post("/runs/{run_id}/events/ticket")
async def run_events_ticket(run_id: UUID, actor: StaffActor) -> EventsTicket:
    return issue_events_ticket(run_id, actor, get_demo_settings(), time.time())


@stream_router.get(
    "/runs/{run_id}/events",
    response_class=EventSourceResponse,
    dependencies=[Depends(require_staff_stream)],
)
async def run_events(
    run_id: UUID,
    container: AppContainer,
    last_event_id: Annotated[int | None, Header()] = None,
) -> AsyncIterator[ServerSentEvent]:
    async for event in container.run_events.follow(run_id, after_id=last_event_id or 0):
        yield ServerSentEvent(id=str(event.id), event=event.type, raw_data=event.model_dump_json())


@router.post("/cases/{case_id}/run", status_code=202)
@limiter.limit(SENSITIVE_RATE)
async def run_case(
    request: Request, case_id: UUID, actor: StaffActor, container: AppContainer
) -> RunAccepted:
    return await container.investigation.start_run(case_id, actor_id=actor.id)


@router.post("/cases/{case_id}/agent-messages", status_code=202)
@limiter.limit(FOLLOW_UP_RATE)
async def ask_agent(
    request: Request,
    case_id: UUID,
    question: AgentQuestion,
    actor: StaffActor,
    container: AppContainer,
) -> RunAccepted:
    return await container.investigation.send_message(case_id, question.text, actor_id=actor.id)


@router.get("/cases/{case_id}/agent-messages")
async def list_agent_messages(
    case_id: UUID, _: StaffActor, container: AppContainer
) -> list[AgentExchange]:
    return await container.investigation.exchanges(case_id)
