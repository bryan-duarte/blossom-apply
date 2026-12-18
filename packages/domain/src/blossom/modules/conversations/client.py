from typing import Protocol
from uuid import UUID

from blossom.modules.conversations.contract import (
    MemberConversation,
    MemberConversationSummary,
    NewMessage,
    OpenConversation,
)


class ConversationsClient(Protocol):
    async def open_conversation(self, conversation_id: int) -> OpenConversation | None: ...

    async def ids_waiting_for_bank(self) -> list[int]: ...

    async def mark_in_review(self, conversation_id: int) -> None: ...

    async def set_language(self, message_id: int, language: str) -> None: ...

    async def reply(
        self, conversation_id: int, author_id: str, body: str, reply_id: UUID
    ) -> None: ...


# Inbound: the use cases the API may call. The container exposes the module as this type.
class ConversationCommands(Protocol):
    async def list_for_member(self, member_id: int) -> list[MemberConversationSummary]: ...

    async def send(self, member_id: int, message: NewMessage) -> MemberConversation: ...

    async def thread(self, member_id: int, conversation_id: int) -> MemberConversation: ...
