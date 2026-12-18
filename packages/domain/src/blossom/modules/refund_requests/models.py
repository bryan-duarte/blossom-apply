from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import BigInteger, DateTime, ForeignKey, Identity, Numeric, String, Text, func, text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID
from sqlalchemy.orm import Mapped, mapped_column

from blossom.core.db.ops_base import OpsBase

MONEY = Numeric(12, 2)
WRITE_ONLY_FOR_AGENT = {"implicit_returning": False}


class RefundRequest(OpsBase):
    __tablename__ = "refund_requests"

    id: Mapped[UUID] = mapped_column(PostgresUUID(as_uuid=True), primary_key=True)
    case_id: Mapped[UUID] = mapped_column(PostgresUUID(as_uuid=True), ForeignKey("cases.id"))
    run_id: Mapped[UUID] = mapped_column(PostgresUUID(as_uuid=True), unique=True)
    status: Mapped[str] = mapped_column(String(24))
    recommendation: Mapped[str] = mapped_column(String(16))
    amount: Mapped[Decimal] = mapped_column(MONEY)
    sub_account_id: Mapped[int | None]
    fee_transaction_ids: Mapped[list[int]] = mapped_column(ARRAY(BigInteger))
    rules_version: Mapped[int]
    verdict: Mapped[str] = mapped_column(String(16))
    requires_supervisor: Mapped[bool]
    agent_confidence: Mapped[Decimal] = mapped_column(Numeric(4, 3))
    summary: Mapped[str] = mapped_column(Text)
    draft_reply: Mapped[str] = mapped_column(Text)
    final_reply: Mapped[str | None] = mapped_column(Text)
    facts: Mapped[dict[str, Any]] = mapped_column(JSONB)
    version: Mapped[int] = mapped_column(server_default=text("1"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RefundRequestEvidence(OpsBase):
    __tablename__ = "refund_request_evidence"
    __table_args__ = WRITE_ONLY_FOR_AGENT

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    refund_request_id: Mapped[UUID] = mapped_column(
        PostgresUUID(as_uuid=True), ForeignKey("refund_requests.id")
    )
    ordinal: Mapped[int]
    transaction_id: Mapped[int]
    kind: Mapped[str] = mapped_column(String(16))
    posted_on: Mapped[date]
    description: Mapped[str] = mapped_column(Text)
    amount: Mapped[Decimal] = mapped_column(MONEY)
    balance_after: Mapped[Decimal] = mapped_column(MONEY)
    posting_ref: Mapped[str] = mapped_column(String(20))


class RefundRequestCitation(OpsBase):
    __tablename__ = "refund_request_citations"
    __table_args__ = WRITE_ONLY_FOR_AGENT

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    refund_request_id: Mapped[UUID] = mapped_column(
        PostgresUUID(as_uuid=True), ForeignKey("refund_requests.id")
    )
    chunk_id: Mapped[int] = mapped_column(BigInteger)
    document_title: Mapped[str] = mapped_column(String(200))
    heading: Mapped[str] = mapped_column(Text)
    quote: Mapped[str] = mapped_column(Text)


class RefundRequestCheck(OpsBase):
    __tablename__ = "refund_request_checks"
    __table_args__ = WRITE_ONLY_FOR_AGENT

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    refund_request_id: Mapped[UUID] = mapped_column(
        PostgresUUID(as_uuid=True), ForeignKey("refund_requests.id")
    )
    source: Mapped[str] = mapped_column(String(24))
    check_id: Mapped[str] = mapped_column(String(32))
    effect: Mapped[str] = mapped_column(String(16))
    reason_code: Mapped[str | None] = mapped_column(String(64))
    requires_supervisor: Mapped[bool]
