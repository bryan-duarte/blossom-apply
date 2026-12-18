from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID
from sqlalchemy.orm import Mapped, mapped_column

from blossom.core.db.ops_base import OpsBase


class Decision(OpsBase):
    __tablename__ = "decisions"

    id: Mapped[UUID] = mapped_column(PostgresUUID(as_uuid=True), primary_key=True)
    refund_request_id: Mapped[UUID] = mapped_column(
        PostgresUUID(as_uuid=True), ForeignKey("refund_requests.id")
    )
    case_id: Mapped[UUID] = mapped_column(PostgresUUID(as_uuid=True), ForeignKey("cases.id"))
    actor_role: Mapped[str] = mapped_column(String(16))
    actor_id: Mapped[str] = mapped_column(String(32))
    action: Mapped[str] = mapped_column(String(16))
    reason_code: Mapped[str | None] = mapped_column(String(32))
    note: Mapped[str | None] = mapped_column(Text)
    draft_reply: Mapped[str] = mapped_column(Text)
    final_reply: Mapped[str] = mapped_column(Text)
    reply_edited: Mapped[bool]
    rules_version: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
