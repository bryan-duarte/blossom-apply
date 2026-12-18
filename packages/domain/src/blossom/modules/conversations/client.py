from typing import Protocol
from uuid import UUID

from blossom.modules.conversations.contract import OpenConversation


class ConversationsClient(Protocol):
    async def open_conversation(self, conversation_id: int) -> OpenConversation | None: ...

    async def ids_waiting_for_bank(self) -> list[int]: ...

    async def mark_in_review(self, conversation_id: int) -> None: ...

    async def set_language(self, message_id: int, language: str) -> None: ...

    async def reply(
        self, conversation_id: int, author_id: str, body: str, reply_id: UUID
    ) -> None: ...
