from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SUBJECT_MAX_CHARS = 120
BODY_MAX_CHARS = 2000


class ConversationStatus(StrEnum):
    WAITING_FOR_BANK = "waiting_for_bank"
    WAITING_FOR_MEMBER = "waiting_for_member"
    READ_BY_BANK = "read_by_bank"
    CLOSED = "closed"


class MemberStatusStep(StrEnum):
    RECEIVED = "received"
    IN_REVIEW = "in_review"
    ANSWERED = "answered"


class NewMessage(BaseModel):
    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)

    subject: str = Field(min_length=1, max_length=SUBJECT_MAX_CHARS)
    body: str = Field(min_length=1, max_length=BODY_MAX_CHARS)
    transaction_id: int | None = Field(default=None, gt=0)


class ConversationMessage(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: int
    author_id: str
    body: str
    created_at: datetime


class ConversationRecord(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: int
    member_id: int
    subject: str
    status: ConversationStatus
    created_at: datetime
    transaction_id: int | None


class OpenConversation(BaseModel):
    model_config = ConfigDict(frozen=True)

    conversation_id: int
    member_id: int
    subject: str
    member_text: str
    first_message_id: int
    account_last4: str | None
    transaction_id: int | None = None


class MemberMessage(BaseModel):
    model_config = ConfigDict(frozen=True)

    author: Literal["member", "credit_union"]
    body: str
    created_at: datetime


class MemberConversationSummary(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: int
    subject: str
    step: MemberStatusStep
    created_at: datetime
    transaction_id: int | None


class MemberConversation(MemberConversationSummary):
    messages: list[MemberMessage]
