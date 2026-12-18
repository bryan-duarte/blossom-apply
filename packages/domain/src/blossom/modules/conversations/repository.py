from datetime import datetime
from uuid import UUID

from sqlalchemy import func, insert, select, update
from sqlalchemy.dialects.postgresql import insert as upsert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from blossom.core.db.core_schema import Account, Conversation, Message, SubAccount, Transaction
from blossom.modules.conversations.contract import (
    ConversationMessage,
    ConversationRecord,
    ConversationStatus,
    NewMessage,
    OpenConversation,
)
from blossom.modules.conversations.errors import NotARefundableFee, TransactionNotFound

ACCOUNT_HINT_DIGITS = 4
REFUND_MARKER = "fee refund"


def _is_refundable_fee(description: str, fee_descriptions: list[str]) -> bool:
    text = description.lower()
    if REFUND_MARKER in text:
        return False
    return any(fee.lower() in text for fee in fee_descriptions)


async def _check_own_fee(
    session: AsyncSession, member_id: int, transaction_id: int, fee_descriptions: list[str]
) -> None:
    # Intake trusts this link to mean "a fee refund request", so only a refundable fee may be
    # linked, judged with the same fee descriptions as the refund rules.
    description = await session.scalar(
        select(Transaction.description)
        .join(SubAccount, SubAccount.id == Transaction.sub_account_id)
        .join(Account, Account.id == SubAccount.account_id)
        .where(
            Transaction.id == transaction_id,
            Account.member_id == member_id,
            Transaction.amount < 0,
        )
    )
    if description is None:
        raise TransactionNotFound()
    if not _is_refundable_fee(description, fee_descriptions):
        raise NotARefundableFee()


class ConversationsRepository:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def create(
        self,
        member_id: int,
        message: NewMessage,
        sent_at: datetime,
        fee_descriptions: list[str],
    ) -> int:
        async with self._sessions.begin() as session:
            if message.transaction_id is not None:
                await _check_own_fee(session, member_id, message.transaction_id, fee_descriptions)
            created = await session.execute(
                insert(Conversation)
                .values(
                    member_id=member_id,
                    subject=message.subject,
                    status=ConversationStatus.WAITING_FOR_BANK,
                    created_at=sent_at,
                    transaction_id=message.transaction_id,
                )
                .returning(Conversation.id)
            )
            conversation_id = created.scalar_one()
            await session.execute(
                insert(Message).values(
                    conversation_id=conversation_id,
                    author_id=str(member_id),
                    body=message.body,
                    created_at=sent_at,
                )
            )
        return conversation_id

    async def list_for_member(self, member_id: int) -> list[ConversationRecord]:
        async with self._sessions() as session:
            rows = await session.scalars(
                select(Conversation)
                .where(Conversation.member_id == member_id)
                .order_by(Conversation.created_at.desc())
            )
            return [ConversationRecord.model_validate(row, from_attributes=True) for row in rows]

    async def find_for_member(
        self, member_id: int, conversation_id: int
    ) -> ConversationRecord | None:
        async with self._sessions() as session:
            row = await session.scalar(
                select(Conversation).where(
                    Conversation.id == conversation_id, Conversation.member_id == member_id
                )
            )
            return ConversationRecord.model_validate(row, from_attributes=True) if row else None

    async def messages(self, conversation_id: int) -> list[ConversationMessage]:
        async with self._sessions() as session:
            rows = await session.scalars(
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.created_at, Message.id)
            )
            return [ConversationMessage.model_validate(row, from_attributes=True) for row in rows]

    async def open_conversation(self, conversation_id: int) -> OpenConversation | None:
        async with self._sessions() as session:
            conversation = await session.get(Conversation, conversation_id)
            if conversation is None:
                return None
            member_messages = list(
                await session.scalars(
                    select(Message)
                    .where(
                        Message.conversation_id == conversation_id,
                        Message.author_id == str(conversation.member_id),
                    )
                    .order_by(Message.created_at, Message.id)
                )
            )
            if not member_messages:
                return None
            account_number = await session.scalar(
                select(Account.account_number)
                .where(Account.member_id == conversation.member_id)
                .order_by(Account.is_primary.desc(), Account.id)
                .limit(1)
            )
        return OpenConversation(
            conversation_id=conversation.id,
            member_id=conversation.member_id,
            subject=conversation.subject,
            member_text="\n\n".join(message.body for message in member_messages),
            first_message_id=member_messages[0].id,
            account_last4=account_number[-ACCOUNT_HINT_DIGITS:] if account_number else None,
            transaction_id=conversation.transaction_id,
        )

    async def ids_waiting_for_bank(self) -> list[int]:
        waiting = (ConversationStatus.WAITING_FOR_BANK, ConversationStatus.READ_BY_BANK)
        async with self._sessions() as session:
            return list(
                await session.scalars(
                    select(Conversation.id).where(Conversation.status.in_(waiting))
                )
            )

    async def set_status(self, conversation_id: int, status: ConversationStatus) -> None:
        async with self._sessions.begin() as session:
            await session.execute(
                update(Conversation).where(Conversation.id == conversation_id).values(status=status)
            )

    async def set_language(self, message_id: int, language: str) -> None:
        async with self._sessions.begin() as session:
            await session.execute(
                update(Message).where(Message.id == message_id).values(language=language)
            )

    async def post_staff_reply(
        self,
        conversation_id: int,
        author_id: str,
        body: str,
        reply_id: UUID,
        status: ConversationStatus,
    ) -> None:
        """Safe to call again with the same reply_id: the message is posted once."""
        async with self._sessions.begin() as session:
            await session.execute(
                upsert(Message)
                .values(
                    conversation_id=conversation_id,
                    author_id=author_id,
                    body=body,
                    reply_id=reply_id,
                    created_at=func.now(),
                )
                .on_conflict_do_nothing(index_elements=[Message.reply_id])
            )
            await session.execute(
                update(Conversation).where(Conversation.id == conversation_id).values(status=status)
            )
