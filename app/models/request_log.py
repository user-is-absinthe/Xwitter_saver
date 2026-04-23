from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Integer, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.utils.time import utcnow


class RequestLog(Base):
    __tablename__ = "request_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tg_user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    tg_user_version_id: Mapped[int | None] = mapped_column(ForeignKey("tg_user_versions.id"), nullable=True)
    requester_chat_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    requester_message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    raw_url: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    x_post_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    cached_post_id: Mapped[int | None] = mapped_column(ForeignKey("cached_posts.id"), nullable=True)
    cache_chat_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    cache_message_ids: Mapped[str | None] = mapped_column(Text, nullable=True)
    served_from_cache: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("0"))
    status: Mapped[str] = mapped_column(Text, nullable=False, default="processing", server_default=text("'processing'"))
    error_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

