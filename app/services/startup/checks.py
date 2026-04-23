from __future__ import annotations

import logging

from aiogram import Bot
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.config import settings

logger = logging.getLogger(__name__)


async def run_startup_checks(bot: Bot, engine: AsyncEngine) -> None:
    if not settings.BOT_TOKEN or "replace-me" in settings.BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is not configured in app/config.py")
    if settings.CACHE_CHAT_ID == 0:
        raise RuntimeError("CACHE_CHAT_ID must be set in app/config.py")

    async with engine.begin() as conn:
        await conn.execute(text("SELECT 1"))
        for pragma_name in ("journal_mode", "busy_timeout", "foreign_keys"):
            value = await conn.scalar(text(f"PRAGMA {pragma_name};"))
            logger.info("SQLite pragma %s=%s", pragma_name, value)

    me = await bot.get_me()
    logger.info("Telegram bot check passed for @%s", me.username)

    cache_chat = await bot.get_chat(settings.CACHE_CHAT_ID)
    logger.info("Cache channel check passed: %s (%s)", cache_chat.title, cache_chat.id)
    probe = await bot.send_message(settings.CACHE_CHAT_ID, "Startup check", disable_notification=True)
    await bot.delete_message(settings.CACHE_CHAT_ID, probe.message_id)
