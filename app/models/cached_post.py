from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Integer, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.utils.time import utcnow


class CachedPost(Base):
    __tablename__ = "cached_posts"
    __table_args__ = (UniqueConstraint("x_post_id", name="uq_cached_posts_x_post_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    x_post_id: Mapped[str] = mapped_column(Text, nullable=False)
    original_url: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_url: Mapped[str] = mapped_column(Text, nullable=False)
    author_handle: Mapped[str | None] = mapped_column(Text, nullable=True)
    author_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    post_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    media_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    cache_kind: Mapped[str] = mapped_column(Text, nullable=False, default="unknown", server_default=text("'unknown'"))
    caption_mode: Mapped[str] = mapped_column(Text, nullable=False, default="none", server_default=text("'none'"))
    cache_chat_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    cache_message_ids: Mapped[str | None] = mapped_column(Text, nullable=True)
    cache_first_message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="processing", server_default=text("'processing'"))
    extractor_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

