from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest, TelegramNetworkError
from aiogram.types import FSInputFile, InputMediaPhoto, InputMediaVideo, Message

from app.config import settings
from app.services.telegram.media_downloader import MediaDownloader
from app.services.telegram.planner import PlanItem, TelegramSendPlan
from app.services.xextract.models import MediaItem
from app.utils.errors import DeliveryError

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class CacheSendResult:
    cache_chat_id: int
    cache_message_ids: list[int]
    first_message_id: int
    cache_kind: str
    caption_mode: str


class TelegramCacheSender:
    def __init__(self, bot: Bot, downloader: MediaDownloader) -> None:
        self.bot = bot
        self.downloader = downloader

    async def send_plan(self, cache_chat_id: int, plan: TelegramSendPlan) -> CacheSendResult:
        message_ids: list[int] = []
        for item in plan.items:
            sent_ids = await self._send_item(cache_chat_id, item)
            message_ids.extend(sent_ids)
        if not message_ids:
            raise DeliveryError("План отправки ничего не создал в cache channel.")
        return CacheSendResult(
            cache_chat_id=cache_chat_id,
            cache_message_ids=message_ids,
            first_message_id=message_ids[0],
            cache_kind=plan.cache_kind,
            caption_mode=plan.caption_mode,
        )

    async def _send_item(self, chat_id: int, item: PlanItem) -> list[int]:
        if item.action == "message":
            message = await self.bot.send_message(chat_id, item.text or "")
            return [message.message_id]

        if item.action == "media_group":
            if not settings.FEATURE_DIRECT_URL_SEND:
                temp_paths = [await self.downloader.download(media.url) for media in item.media]
                try:
                    messages = await self.bot.send_media_group(
                        chat_id,
                        await self._build_media_group(item.media, item.text, temp_paths=temp_paths),
                    )
                    return [message.message_id for message in messages]
                finally:
                    for path in temp_paths:
                        self.downloader.cleanup(path)
            try:
                messages = await self.bot.send_media_group(chat_id, await self._build_media_group(item.media, item.text))
                return [message.message_id for message in messages]
            except (TelegramBadRequest, TelegramNetworkError):
                logger.warning("Direct album send failed, retrying with uploaded files")
                temp_paths = [await self.downloader.download(media.url) for media in item.media]
                try:
                    messages = await self.bot.send_media_group(
                        chat_id,
                        await self._build_media_group(item.media, item.text, temp_paths=temp_paths),
                    )
                    return [message.message_id for message in messages]
                finally:
                    for path in temp_paths:
                        self.downloader.cleanup(path)

        media = item.media[0]
        message = await self._send_single_media(chat_id, media, item.text)
        return [message.message_id]

    async def _build_media_group(
        self,
        media_items: list[MediaItem],
        caption: str | None,
        *,
        temp_paths: list[Path] | None = None,
    ) -> list[InputMediaPhoto | InputMediaVideo]:
        media_group: list[InputMediaPhoto | InputMediaVideo] = []
        for index, media in enumerate(media_items):
            current_caption = caption if index == 0 else None
            payload = await self._resolve_payload(media, temp_paths[index] if temp_paths else None)
            if media.kind == "photo":
                media_group.append(InputMediaPhoto(media=payload, caption=current_caption))
            else:
                media_group.append(InputMediaVideo(media=payload, caption=current_caption, supports_streaming=True))
        return media_group

    async def _build_album_media(self, media: MediaItem, caption: str | None):
        if media.kind == "photo":
            payload = await self._direct_or_upload(media)
            return InputMediaPhoto(media=payload, caption=caption)
        payload = await self._direct_or_upload(media)
        return InputMediaVideo(media=payload, caption=caption, supports_streaming=True)

    async def _send_single_media(self, chat_id: int, media: MediaItem, caption: str | None) -> Message:
        if not settings.FEATURE_DIRECT_URL_SEND:
            temp_path = await self.downloader.download(media.url)
            try:
                payload = FSInputFile(str(temp_path))
                return await self._send_media_with_payload(chat_id, media, payload, caption)
            finally:
                self.downloader.cleanup(temp_path)
        try:
            payload = await self._direct_or_upload(media)
            return await self._send_media_with_payload(chat_id, media, payload, caption)
        except (TelegramBadRequest, TelegramNetworkError):
            logger.warning("Direct send failed for %s, retrying with upload", media.url)
            temp_path = await self.downloader.download(media.url)
            try:
                payload = FSInputFile(str(temp_path))
                try:
                    return await self._send_media_with_payload(chat_id, media, payload, caption)
                except TelegramBadRequest:
                    if media.kind == "photo":
                        return await self.bot.send_document(chat_id, payload, caption=caption)
                    raise
            finally:
                self.downloader.cleanup(temp_path)

    async def _send_media_with_payload(self, chat_id: int, media: MediaItem, payload, caption: str | None) -> Message:
        if media.kind == "photo":
            return await self.bot.send_photo(chat_id, payload, caption=caption)
        if media.kind == "video":
            return await self.bot.send_video(chat_id, payload, caption=caption, supports_streaming=True)
        if media.kind == "animation":
            return await self.bot.send_animation(chat_id, payload, caption=caption)
        return await self.bot.send_document(chat_id, payload, caption=caption)

    async def _resolve_payload(self, media: MediaItem, temp_path: Path | None = None):
        if temp_path is not None:
            return FSInputFile(str(temp_path))
        return await self._direct_or_upload(media)

    async def _direct_or_upload(self, media: MediaItem):
        return media.url
