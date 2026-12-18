from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

MAX_REFUND_AMOUNT = Decimal("500")


class MemberRecord(BaseModel):
    model_config = ConfigDict(frozen=True)

    member_id: int
    name: str
    email: str
    phone: str
    member_since: date
    unpaid_debts: Decimal = Decimal("0")
    fraud_flag: bool = False


class MemberProfile(BaseModel):
    model_config = ConfigDict(frozen=True)

    member_id: int
    name: str
    email: str
    phone: str
    member_since: date
    in_good_standing: bool
    unpaid_debts: Decimal
    fraud_flag: bool


class RefundCommand(BaseModel):
    model_config = ConfigDict(frozen=True)

    idem_key: UUID
    sub_account_id: int
    amount: Decimal = Field(gt=0, le=MAX_REFUND_AMOUNT, decimal_places=2)
    description: str = Field(min_length=1, max_length=200)


class RefundReceipt(BaseModel):
    model_config = ConfigDict(frozen=True)

    idem_key: UUID
    transaction_id: int
    posted_at: datetime


class ErrorBody(BaseModel):
    code: str
