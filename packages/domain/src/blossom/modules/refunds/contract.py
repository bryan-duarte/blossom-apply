from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class OutboxStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class RefundJob(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    case_id: UUID
    idem_key: UUID
    sub_account_id: int
    amount: Decimal
    final_reply: str
    attempts: int


class ReplyJob(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    case_id: UUID
    conversation_id: int
    author_id: str
    body: str
    attempts: int


class RefundOrder(BaseModel):
    model_config = ConfigDict(frozen=True)

    case_id: UUID
    refund_request_id: UUID
    sub_account_id: int
    fee_transaction_ids: list[int]
    amount: Decimal
    final_reply: str


class ReplyOrder(BaseModel):
    model_config = ConfigDict(frozen=True)

    case_id: UUID
    conversation_id: int
    author_id: str
    body: str
