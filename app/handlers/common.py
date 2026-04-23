from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

router = Router()


@router.message(Command("start"))
async def start_handler(message: Message) -> None:
    await message.answer(
        "Отправьте ссылку на публичный пост X/Twitter, и я достану текст и медиа, "
        "а затем выдам результат из Telegram-кеша."
    )


@router.message(Command("help"))
async def help_handler(message: Message) -> None:
    await message.answer(
        "Поддерживаются ссылки вида:\n"
        "https://x.com/<user>/status/<id>\n"
        "https://twitter.com/<user>/status/<id>\n\n"
        "Бот кэширует результат в приватном канале и при повторных запросах копирует его оттуда."
    )

