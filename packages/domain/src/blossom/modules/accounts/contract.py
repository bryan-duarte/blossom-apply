from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class AccountTransaction(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: int
    date: date
    description: str
    amount: Decimal
    balance_after: Decimal
    refundable_fee: bool


class MemberAccount(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    last4: str
    available: Decimal
    transactions: list[AccountTransaction]
