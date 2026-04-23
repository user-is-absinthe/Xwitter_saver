from __future__ import annotations

import logging

from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.request_log import RequestLog
from app.repositories.request_logs import RequestLogsRepository
from app.services.cache.cache_service import CacheService
from app.services.telegram.delivery import TelegramDeliveryService
from app.services.users.user_versioning import UserVersioningService
from app.utils.errors import CacheBrokenError, InvalidXUrlError
from app.utils.json_utils import dumps_int_list, loads_int_list
from app.utils.time import utcnow
from app.utils.urls import extract_first_x_url, normalize_x_url

logger = logging.getLogger(__name__)


class RequestService:
    def __init__(
        self,
        session: AsyncSession,
        user_versioning: UserVersioningService,
        cache_service: CacheService,
        delivery_service: TelegramDeliveryService,
    ) -> None:
        self.session = session
        self.user_versioning = user_versioning
        self.cache_service = cache_service
        self.delivery_service = delivery_service
        self.request_logs = RequestLogsRepository(session)

    async def handle_message(self, message: Message) -> None:
        if message.from_user is None:
            return

        raw_url = extract_first_x_url(message.text or "")
        if not raw_url:
            await message.answer("Пришлите ссылку на публичный пост X/Twitter.")
            return

        user_version = await self.user_versioning.touch_user(message.from_user)
        request_log = await self.request_logs.add(
            RequestLog(
                tg_user_id=message.from_user.id,
                tg_user_version_id=user_version.id,
                requester_chat_id=message.chat.id,
                requester_message_id=message.message_id,
                raw_url=raw_url,
                status="processing",
            )
        )
        await self.session.commit()

        try:
            normalized = normalize_x_url(raw_url)
            request_log.normalized_url = normalized.normalized_url
            request_log.x_post_id = normalized.post_id
            await self.session.commit()

            cached_post, cache_hit = await self.cache_service.get_or_build(
                x_post_id=normalized.post_id,
                original_url=normalized.original_url,
                normalized_url=normalized.normalized_url,
            )
            await self._deliver_cached(message, request_log, cached_post, cache_hit=cache_hit)
        except InvalidXUrlError as exc:
            await self._fail_request(message, request_log, str(exc))
        except CacheBrokenError as exc:
            logger.warning("Broken cache detected for %s", request_log.x_post_id)
            if settings.CACHE_REBUILD_ON_BROKEN and request_log.x_post_id:
                cached = await self.cache_service.repo.get_by_x_post_id(request_log.x_post_id)
                if cached:
                    await self.cache_service.mark_broken(cached, str(exc))
                try:
                    normalized = normalize_x_url(raw_url)
                    rebuilt, _ = await self.cache_service.get_or_build(
                        x_post_id=normalized.post_id,
                        original_url=normalized.original_url,
                        normalized_url=normalized.normalized_url,
                    )
                    await self._deliver_cached(message, request_log, rebuilt, cache_hit=False)
                    return
                except Exception as rebuild_exc:
                    await self._fail_request(message, request_log, str(rebuild_exc))
                    return
            await self._fail_request(message, request_log, str(exc))
        except Exception as exc:
            await self._fail_request(message, request_log, str(exc))

    async def _deliver_cached(self, message: Message, request_log: RequestLog, cached_post, *, cache_hit: bool) -> None:
        cache_message_ids = loads_int_list(cached_post.cache_message_ids)
        await self.delivery_service.deliver(
            target_chat_id=message.chat.id,
            cache_chat_id=cached_post.cache_chat_id,
            message_ids=cache_message_ids,
        )
        request_log.cached_post_id = cached_post.id
        request_log.cache_chat_id = cached_post.cache_chat_id
        request_log.cache_message_ids = dumps_int_list(cache_message_ids)
        request_log.served_from_cache = cache_hit
        request_log.status = "success"
        request_log.responded_at = utcnow()
        await self.session.commit()

    async def _fail_request(self, message: Message, request_log: RequestLog, error_text: str) -> None:
        request_log.status = "error"
        request_log.error_text = error_text[:2000]
        request_log.responded_at = utcnow()
        await self.session.commit()
        await message.answer(f"Не удалось обработать ссылку.\n\n{error_text}")
