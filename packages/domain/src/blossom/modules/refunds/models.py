from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import BigInteger, DateTime, ForeignKey, Numeric, String, Text, func, text
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID
from sqlalchemy.orm import Mapped, mapped_column

from blossom.core.db.ops_base import OpsBase


class RefundOutbox(OpsBase):
    __tablename__ = "refunds"

    id: Mapped[UUID] = mapped_column(PostgresUUID(as_uuid=True), primary_key=True)
    case_id: Mapped[UUID] = mapped_column(
        PostgresUUID(as_uuid=True), ForeignKey("cases.id"), unique=True
    )
    refund_request_id: Mapped[UUID] = mapped_column(
        PostgresUUID(as_uuid=True), ForeignKey("refund_requests.id")
    )
    idem_key: Mapped[UUID] = mapped_column(PostgresUUID(as_uuid=True), unique=True)
    sub_account_id: Mapped[int]
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    final_reply: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16))
    attempts: Mapped[int] = mapped_column(server_default=text("0"))
    next_attempt_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    lease_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    provider_transaction_id: Mapped[int | None]
    last_error_code: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RefundedFee(OpsBase):
    """One row per fee that a refund pays back, while that refund has not failed."""

    __tablename__ = "refunded_fees"

    transaction_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    refund_id: Mapped[UUID] = mapped_column(PostgresUUID(as_uuid=True), ForeignKey("refunds.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class MemberReply(OpsBase):
    __tablename__ = "member_replies"

    id: Mapped[UUID] = mapped_column(PostgresUUID(as_uuid=True), primary_key=True)
    case_id: Mapped[UUID] = mapped_column(PostgresUUID(as_uuid=True), ForeignKey("cases.id"))
    conversation_id: Mapped[int]
    author_id: Mapped[str] = mapped_column(String(32))
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16))
    attempts: Mapped[int] = mapped_column(server_default=text("0"))
    next_attempt_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    lease_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
