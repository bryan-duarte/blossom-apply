from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import DateTime, Numeric, String, Text, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID
from sqlalchemy.orm import Mapped, mapped_column

from blossom.core.db.ops_base import OpsBase


class Case(OpsBase):
    __tablename__ = "cases"

    id: Mapped[UUID] = mapped_column(
        PostgresUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    conversation_id: Mapped[int] = mapped_column(unique=True)
    member_id: Mapped[int]
    subject: Mapped[str] = mapped_column(String(200))
    account_last4: Mapped[str | None] = mapped_column(String(4))
    status: Mapped[str] = mapped_column(String(32))
    topic: Mapped[str | None] = mapped_column(String(32))
    topic_probability: Mapped[Decimal] = mapped_column(Numeric(4, 3))
    injection_detected: Mapped[bool]
    risk_level: Mapped[str] = mapped_column(String(16))
    risk_reasons: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    masked_body: Mapped[str | None] = mapped_column(Text)
    language: Mapped[str | None] = mapped_column(String(8))
    pii_findings: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    attention_reason_code: Mapped[str | None] = mapped_column(String(64))
    jev_model: Mapped[str | None] = mapped_column(String(80))
    intake_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    version: Mapped[int] = mapped_column(server_default=text("1"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
