from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.bot import create_dispatcher
from app.config import settings
from app.db.session import SessionLocal, engine
from app.services.cache.cache_service import CacheService
from app.services.requests.request_service import RequestService
from app.services.startup.checks import run_startup_checks
from app.services.telegram.delivery import TelegramDeliveryService
from app.services.telegram.media_downloader import MediaDownloader
from app.services.telegram.planner import TelegramSendPlanner
from app.services.telegram.sender import TelegramCacheSender
from app.services.users.user_versioning import UserVersioningService
from app.services.xextract.fallback import build_default_extractor
from app.services.xextract.html_extractor import HtmlXPostExtractor


def configure_logging() -> None:
    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )


def build_request_service_factory(bot: Bot, downloader: MediaDownloader, extractor) -> Callable[[AsyncSession], RequestService]:
    def factory(session: AsyncSession) -> RequestService:
        planner = TelegramSendPlanner()
        cache_sender = TelegramCacheSender(bot=bot, downloader=downloader)
        cache_service = CacheService(
            session=session,
            extractor=extractor,
            planner=planner,
            cache_sender=cache_sender,
        )
        user_versioning = UserVersioningService(session)
        delivery_service = TelegramDeliveryService(bot)
        return RequestService(
            session=session,
            user_versioning=user_versioning,
            cache_service=cache_service,
            delivery_service=delivery_service,
        )

    return factory


async def run() -> None:
    configure_logging()
    settings.TEMP_DIR.mkdir(parents=True, exist_ok=True)

    html_extractor = HtmlXPostExtractor()
    extractor = build_default_extractor(html_extractor)
    downloader = MediaDownloader()
    bot = Bot(settings.BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dispatcher = create_dispatcher()
    dispatcher["session_factory"] = SessionLocal
    dispatcher["request_service_factory"] = build_request_service_factory(bot, downloader, extractor)

    try:
        await run_startup_checks(bot, engine)
        await dispatcher.start_polling(bot, allowed_updates=["message"])
    finally:
        await html_extractor.aclose()
        await downloader.aclose()
        await bot.session.close()
        await engine.dispose()


def main() -> None:
    asyncio.run(run())


if __name__ == "__main__":
    main()
