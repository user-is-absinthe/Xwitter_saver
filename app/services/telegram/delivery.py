from __future__ import annotations

import logging

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest

from app.utils.errors import CacheBrokenError, DeliveryError

logger = logging.getLogger(__name__)


class TelegramDeliveryService:
    def __init__(self, bot: Bot) -> None:
        self.bot = bot

    async def deliver(self, target_chat_id: int, cache_chat_id: int, message_ids: list[int]) -> list[int]:
        if not message_ids:
            raise DeliveryError("В кеше нет message_id для копирования.")
        try:
            if len(message_ids) == 1:
                message = await self.bot.copy_message(
                    chat_id=target_chat_id,
                    from_chat_id=cache_chat_id,
                    message_id=message_ids[0],
                )
                return [message.message_id]
            messages = await self.bot.copy_messages(
                chat_id=target_chat_id,
                from_chat_id=cache_chat_id,
                message_ids=message_ids,
            )
            return [msg.message_id for msg in messages]
        except TelegramBadRequest as exc:
            logger.warning("copyMessages/copyMessage failed: %s", exc)
            try:
                copied_ids: list[int] = []
                for message_id in message_ids:
                    message = await self.bot.copy_message(
                        chat_id=target_chat_id,
                        from_chat_id=cache_chat_id,
                        message_id=message_id,
                    )
                    copied_ids.append(message.message_id)
                return copied_ids
            except TelegramBadRequest as inner_exc:
                raise CacheBrokenError("Не удалось скопировать сообщения из cache channel.") from inner_exc

