from __future__ import annotations

import asyncio
import logging

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.cached_post import CachedPost
from app.repositories.cached_posts import CachedPostsRepository
from app.services.telegram.planner import TelegramSendPlanner
from app.services.telegram.sender import CacheSendResult, TelegramCacheSender
from app.services.xextract.base import XPostExtractor
from app.utils.json_utils import dumps_int_list
from app.utils.errors import CacheBrokenError, ExtractionError
from app.utils.time import utcnow

logger = logging.getLogger(__name__)


class CacheService:
    def __init__(
        self,
        session: AsyncSession,
        extractor: XPostExtractor,
        planner: TelegramSendPlanner,
        cache_sender: TelegramCacheSender,
    ) -> None:
        self.session = session
        self.repo = CachedPostsRepository(session)
        self.extractor = extractor
        self.planner = planner
        self.cache_sender = cache_sender

    async def get_ready_cache(self, x_post_id: str) -> CachedPost | None:
        cached_post = await self.repo.get_by_x_post_id(x_post_id)
        if cached_post and cached_post.status == "ready":
            return cached_post
        return None

    async def get_or_build(
        self,
        *,
        x_post_id: str,
        original_url: str,
        normalized_url: str,
    ) -> tuple[CachedPost, bool]:
        cached_post = await self.repo.get_by_x_post_id(x_post_id)
        if cached_post and cached_post.status == "ready":
            return cached_post, True

        if cached_post and cached_post.status == "processing":
            return await self._wait_for_ready(x_post_id), True

        if cached_post and cached_post.status == "error":
            cached_post.status = "processing"
            cached_post.error_text = None
            cached_post.updated_at = utcnow()
            await self.session.flush()
        else:
            cached_post = CachedPost(
                x_post_id=x_post_id,
                original_url=original_url,
                normalized_url=normalized_url,
                status="processing",
            )
            try:
                await self.repo.add(cached_post)
                await self.session.commit()
            except IntegrityError:
                await self.session.rollback()
                return await self._wait_for_ready(x_post_id), True

        try:
            post = await self.extractor.extract(normalized_url)
            plan = self.planner.build(post)
            result = await self.cache_sender.send_plan(settings.CACHE_CHAT_ID, plan)
            self._apply_ready(cached_post, post, result)
            await self.session.commit()
            return cached_post, False
        except Exception as exc:
            await self.session.rollback()
            await self._mark_error(x_post_id, str(exc))
            if isinstance(exc, (ExtractionError, CacheBrokenError)):
                raise
            raise

    async def mark_broken(self, cached_post: CachedPost, error_text: str) -> None:
        cached_post.status = "error"
        cached_post.error_text = error_text
        cached_post.updated_at = utcnow()
        await self.session.commit()

    async def _wait_for_ready(self, x_post_id: str) -> CachedPost:
        deadline = asyncio.get_running_loop().time() + settings.CACHE_WAIT_SECONDS
        while asyncio.get_running_loop().time() < deadline:
            await asyncio.sleep(settings.CACHE_WAIT_POLL_INTERVAL)
            await self.session.rollback()
            cached_post = await self.repo.get_by_x_post_id(x_post_id)
            if cached_post and cached_post.status == "ready":
                return cached_post
            if cached_post and cached_post.status == "error":
                raise ExtractionError(cached_post.error_text or "Кеш поста завершился ошибкой.")
        raise ExtractionError("Кеш поста еще строится, попробуйте снова через несколько секунд.")

    def _apply_ready(self, cached_post: CachedPost, post, result: CacheSendResult) -> None:
        cached_post.original_url = post.canonical_url
        cached_post.normalized_url = post.canonical_url
        cached_post.author_handle = post.author_handle
        cached_post.author_name = post.author_name
        cached_post.post_text = post.text
        cached_post.media_count = len(post.media)
        cached_post.cache_kind = result.cache_kind
        cached_post.caption_mode = result.caption_mode
        cached_post.cache_chat_id = result.cache_chat_id
        cached_post.cache_message_ids = dumps_int_list(result.cache_message_ids)
        cached_post.cache_first_message_id = result.first_message_id
        cached_post.status = "ready"
        cached_post.extractor_name = getattr(self.extractor, "name", self.extractor.__class__.__name__)
        cached_post.error_text = None
        cached_post.updated_at = utcnow()

    async def _mark_error(self, x_post_id: str, error_text: str) -> None:
        cached_post = await self.repo.get_by_x_post_id(x_post_id)
        if cached_post:
            cached_post.status = "error"
            cached_post.error_text = error_text[:2000]
            cached_post.updated_at = utcnow()
            await self.session.commit()
