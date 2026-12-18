from collections.abc import AsyncIterator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header
from fastapi.sse import EventSourceResponse, ServerSentEvent

from blossom.api.actor import require_staff_stream
from blossom.api.deps import container_of
from blossom.container import Container

router = APIRouter(tags=["runs"])

AppContainer = Annotated[Container, Depends(container_of)]


@router.get(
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
