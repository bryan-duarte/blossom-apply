from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Request

from blossom.api.actor import MemberActor
from blossom.api.deps import container_of
from blossom.api.rate_limit import SENSITIVE_RATE, limiter
from blossom.container import Container
from blossom.modules.accounts.contract import MemberAccount
from blossom.modules.conversations.contract import (
    MemberConversation,
    MemberConversationSummary,
    NewMessage,
)
from blossom.modules.investigation.contract import PipelineProgress

router = APIRouter(prefix="/member", tags=["member"])

AppContainer = Annotated[Container, Depends(container_of)]


@router.post("/conversations", status_code=201)
@limiter.limit(SENSITIVE_RATE)
async def send_message(
    request: Request,
    message: NewMessage,
    actor: MemberActor,
    container: AppContainer,
    background_tasks: BackgroundTasks,
) -> MemberConversation:
    conversation = await container.conversations.send(int(actor.id), message)
    background_tasks.add_task(container.intake.process, conversation.id)
    return conversation


@router.get("/conversations")
async def list_conversations(
    actor: MemberActor, container: AppContainer
) -> list[MemberConversationSummary]:
    return await container.conversations.list_for_member(int(actor.id))


@router.get("/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: int, actor: MemberActor, container: AppContainer
) -> MemberConversation:
    return await container.conversations.thread(int(actor.id), conversation_id)


@router.get("/conversations/{conversation_id}/progress")
async def get_progress(
    conversation_id: int, actor: MemberActor, container: AppContainer
) -> PipelineProgress:
    # The thread lookup answers 404 when the conversation is not this member's.
    await container.conversations.thread(int(actor.id), conversation_id)
    return await container.investigation.pipeline_progress(conversation_id)


@router.get("/account")
async def get_account(actor: MemberActor, container: AppContainer) -> MemberAccount:
    return await container.accounts.checking(int(actor.id))
