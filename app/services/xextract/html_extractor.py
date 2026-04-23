from __future__ import annotations

import json
import logging
from html import unescape
from typing import Any

import httpx
from bs4 import BeautifulSoup
from tenacity import AsyncRetrying, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.config import settings
from app.services.xextract.models import MediaItem, XPostData
from app.utils.errors import ExtractionError
from app.utils.urls import normalize_x_url

logger = logging.getLogger(__name__)


class HtmlXPostExtractor:
    name = "html"

    def __init__(self) -> None:
        self._client = httpx.AsyncClient(
            follow_redirects=True,
            timeout=settings.X_HTTP_TIMEOUT,
            headers={
                "User-Agent": settings.USER_AGENT,
                "Accept-Language": "en-US,en;q=0.9",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Cache-Control": "no-cache",
            },
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def extract(self, url: str) -> XPostData:
        normalized = normalize_x_url(url)
        html = await self._fetch_html(normalized.normalized_url)
        return self.extract_from_html(normalized.normalized_url, html)

    async def _fetch_html(self, url: str) -> str:
        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(settings.X_HTTP_RETRIES),
            wait=wait_exponential(multiplier=0.5, min=0.5, max=4),
            retry=retry_if_exception_type((httpx.HTTPError, ExtractionError)),
            reraise=True,
        ):
            with attempt:
                response = await self._client.get(url)
                if response.status_code >= 400:
                    raise ExtractionError(f"Публичная страница X недоступна: HTTP {response.status_code}.")
                if "html" not in response.headers.get("content-type", ""):
                    raise ExtractionError("X/Twitter вернул неожиданный ответ вместо HTML.")
                return response.text
        raise ExtractionError("Не удалось получить HTML X/Twitter.")

    def extract_from_html(self, url: str, html: str) -> XPostData:
        normalized = normalize_x_url(url)
        soup = BeautifulSoup(html, "lxml")

        json_ld_objects = self._parse_json_ld(soup)
        raw_meta = self._collect_meta(soup)
        text = self._extract_text(soup, raw_meta, json_ld_objects, normalized.post_id)
        media = self._extract_media(raw_meta, json_ld_objects)
        author_handle, author_name = self._extract_author(raw_meta, json_ld_objects)
        canonical_url = self._extract_canonical_url(soup) or normalized.canonical_url

        if not text and not media:
            raise ExtractionError("Не удалось извлечь ни текст, ни медиа из публичной страницы.")

        return XPostData(
            post_id=normalized.post_id,
            canonical_url=canonical_url,
            author_handle=author_handle,
            author_name=author_name,
            text=text,
            media=media,
            raw_meta=raw_meta,
        )

    def _parse_json_ld(self, soup: BeautifulSoup) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for tag in soup.find_all("script", attrs={"type": "application/ld+json"}):
            try:
                payload = json.loads(tag.get_text(strip=True))
            except json.JSONDecodeError:
                continue
            if isinstance(payload, dict):
                items.append(payload)
            elif isinstance(payload, list):
                items.extend([item for item in payload if isinstance(item, dict)])
        return items

    def _collect_meta(self, soup: BeautifulSoup) -> dict[str, Any]:
        meta: dict[str, Any] = {}
        for tag in soup.find_all("meta"):
            key = tag.get("property") or tag.get("name")
            if key:
                meta[key] = tag.get("content")
        return meta

    def _extract_text(
        self,
        soup: BeautifulSoup,
        meta: dict[str, Any],
        json_ld_objects: list[dict[str, Any]],
        post_id: str,
    ) -> str:
        for item in json_ld_objects:
            text = item.get("articleBody") or item.get("description")
            if isinstance(text, str) and text.strip():
                return self._cleanup_text(text, post_id)

        description = meta.get("og:description") or meta.get("twitter:description") or ""
        if isinstance(description, str) and description.strip():
            return self._cleanup_text(description, post_id)

        title = soup.title.get_text(strip=True) if soup.title else ""
        return self._cleanup_text(title, post_id)

    def _extract_media(self, meta: dict[str, Any], json_ld_objects: list[dict[str, Any]]) -> list[MediaItem]:
        media: list[MediaItem] = []
        images = self._extract_images(meta, json_ld_objects)
        media.extend(images)

        stream_url = meta.get("twitter:player:stream:content_type")
        video_url = meta.get("twitter:player:stream") or meta.get("og:video") or meta.get("twitter:player")
        if isinstance(video_url, str) and video_url.startswith("http"):
            mime_type = stream_url if isinstance(stream_url, str) else None
            media.append(
                MediaItem(
                    kind="animation" if mime_type == "image/gif" else "video",
                    url=video_url,
                    thumbnail_url=meta.get("og:image"),
                    mime_type=mime_type,
                )
            )
        deduped: list[MediaItem] = []
        seen: set[str] = set()
        for item in media:
            if item.url in seen:
                continue
            seen.add(item.url)
            deduped.append(item)
        return deduped

    def _extract_images(self, meta: dict[str, Any], json_ld_objects: list[dict[str, Any]]) -> list[MediaItem]:
        urls: list[str] = []
        for item in json_ld_objects:
            image = item.get("image")
            if isinstance(image, list):
                urls.extend([entry for entry in image if isinstance(entry, str)])
            elif isinstance(image, str):
                urls.append(image)
        for key in ("og:image", "twitter:image"):
            value = meta.get(key)
            if isinstance(value, str) and value.startswith("http"):
                urls.append(value)
        return [MediaItem(kind="photo", url=url, thumbnail_url=url) for url in urls if "profile_images" not in url]

    def _extract_author(
        self,
        meta: dict[str, Any],
        json_ld_objects: list[dict[str, Any]],
    ) -> tuple[str | None, str | None]:
        author_name: str | None = None
        author_handle: str | None = None

        for item in json_ld_objects:
            author = item.get("author")
            if isinstance(author, dict):
                author_name = author_name or author.get("name")
                same_as = author.get("sameAs")
                if isinstance(same_as, str) and same_as.rstrip("/").startswith("https://x.com/"):
                    author_handle = same_as.rstrip("/").rsplit("/", 1)[-1]

        site = meta.get("twitter:site")
        if isinstance(site, str) and site.startswith("@"):
            author_handle = author_handle or site[1:]

        return author_handle, author_name

    def _extract_canonical_url(self, soup: BeautifulSoup) -> str | None:
        canonical = soup.find("link", attrs={"rel": "canonical"})
        href = canonical.get("href") if canonical else None
        return href if isinstance(href, str) and href.startswith("http") else None

    def _cleanup_text(self, text: str, post_id: str) -> str:
        cleaned = unescape(text).strip()
        cleaned = cleaned.replace("\r\n", "\n")
        service_url = f"https://t.co/{post_id}"
        if cleaned.endswith(service_url):
            cleaned = cleaned[: -len(service_url)].rstrip()
        return cleaned

