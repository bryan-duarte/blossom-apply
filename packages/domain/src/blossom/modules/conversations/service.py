from datetime import UTC, datetime
from uuid import UUID

from blossom.modules.conversations.contract import (
    ConversationRecord,
    ConversationStatus,
    MemberConversation,
    MemberConversationSummary,
    MemberMessage,
    MemberStatusStep,
    NewMessage,
    OpenConversation,
)
from blossom.modules.conversations.errors import ConversationNotFound
from blossom.modules.conversations.repository import ConversationsRepository
from blossom.modules.policies.client import PoliciesClient

STEP_BY_STATUS = {
    ConversationStatus.WAITING_FOR_BANK: MemberStatusStep.RECEIVED,
    ConversationStatus.READ_BY_BANK: MemberStatusStep.IN_REVIEW,
    ConversationStatus.WAITING_FOR_MEMBER: MemberStatusStep.ANSWERED,
    ConversationStatus.CLOSED: MemberStatusStep.ANSWERED,
}


def _summary(conversation: ConversationRecord) -> MemberConversationSummary:
    return MemberConversationSummary(
        id=conversation.id,
        subject=conversation.subject,
        step=STEP_BY_STATUS[conversation.status],
        created_at=conversation.created_at,
        transaction_id=conversation.transaction_id,
    )


class ConversationsService:
    def __init__(self, repository: ConversationsRepository, policies: PoliciesClient) -> None:
        self._repository = repository
        self._policies = policies

    async def send(self, member_id: int, message: NewMessage) -> MemberConversation:
        fee_descriptions: list[str] = []
        if message.transaction_id is not None:
            rule_set = await self._policies.active_rule_set()
            fee_descriptions = rule_set.values.refundable_fee_descriptions
        conversation_id = await self._repository.create(
            member_id, message, datetime.now(UTC), fee_descriptions
        )
        return await self.thread(member_id, conversation_id)

    async def list_for_member(self, member_id: int) -> list[MemberConversationSummary]:
        return [_summary(row) for row in await self._repository.list_for_member(member_id)]

    async def thread(self, member_id: int, conversation_id: int) -> MemberConversation:
        conversation = await self._repository.find_for_member(member_id, conversation_id)
        if conversation is None:
            raise ConversationNotFound()
        member_author_id = str(member_id)
        messages = [
            MemberMessage(
                author="member" if message.author_id == member_author_id else "credit_union",
                body=message.body,
                created_at=message.created_at,
            )
            for message in await self._repository.messages(conversation_id)
        ]
        return MemberConversation(**_summary(conversation).model_dump(), messages=messages)

    async def open_conversation(self, conversation_id: int) -> OpenConversation | None:
        return await self._repository.open_conversation(conversation_id)

    async def ids_waiting_for_bank(self) -> list[int]:
        return await self._repository.ids_waiting_for_bank()

    async def mark_in_review(self, conversation_id: int) -> None:
        await self._repository.set_status(conversation_id, ConversationStatus.READ_BY_BANK)

    async def set_language(self, message_id: int, language: str) -> None:
        await self._repository.set_language(message_id, language)

    async def reply(self, conversation_id: int, author_id: str, body: str, reply_id: UUID) -> None:
        await self._repository.post_staff_reply(
            conversation_id, author_id, body, reply_id, ConversationStatus.CLOSED
        )
