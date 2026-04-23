from __future__ import annotations

from collections.abc import Callable

from aiogram import F, Router
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.services.requests.request_service import RequestService
from app.utils.urls import extract_first_x_url

router = Router()


@router.message(F.text)
async def x_link_handler(
    message: Message,
    session_factory: async_sessionmaker[AsyncSession],
    request_service_factory: Callable[[AsyncSession], RequestService],
) -> None:
    if not extract_first_x_url(message.text or ""):
        return
    async with session_factory() as session:
        service = request_service_factory(session)
        await service.handle_message(message)

