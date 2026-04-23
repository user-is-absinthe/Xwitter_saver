from __future__ import annotations

from aiogram import Dispatcher

from app.handlers.common import router as common_router
from app.handlers.x_links import router as x_links_router


def create_dispatcher() -> Dispatcher:
    dispatcher = Dispatcher()
    dispatcher.include_router(common_router)
    dispatcher.include_router(x_links_router)
    return dispatcher

