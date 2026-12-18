from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

MAX_REFUND_AMOUNT = Decimal("500")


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
    amount: Decimal = Field(gt=0, le=MAX_REFUND_AMOUNT)
    description: str


class RefundReceipt(BaseModel):
    model_config = ConfigDict(frozen=True)

    idem_key: UUID
    transaction_id: int
    posted_at: datetime
