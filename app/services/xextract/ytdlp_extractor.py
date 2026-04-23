from __future__ import annotations

import asyncio
import json

from app.services.xextract.models import MediaItem, XPostData
from app.utils.errors import ExtractionError
from app.utils.urls import normalize_x_url


class YtDlpXPostExtractor:
    name = "yt-dlp"

    async def extract(self, url: str) -> XPostData:
        normalized = normalize_x_url(url)
        process = await asyncio.create_subprocess_exec(
            "yt-dlp",
            "--dump-single-json",
            "--skip-download",
            normalized.normalized_url,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await process.communicate()
        if process.returncode != 0:
            raise ExtractionError(stderr.decode().strip() or "yt-dlp не смог извлечь пост.")

        try:
            data = json.loads(stdout.decode())
        except json.JSONDecodeError as exc:
            raise ExtractionError("yt-dlp вернул некорректный JSON.") from exc

        media: list[MediaItem] = []
        ext = data.get("ext")
        url_value = data.get("url")
        if isinstance(url_value, str):
            media.append(
                MediaItem(
                    kind="animation" if ext == "gif" else "video",
                    url=url_value,
                    thumbnail_url=data.get("thumbnail"),
                    width=data.get("width"),
                    height=data.get("height"),
                    duration=data.get("duration"),
                    mime_type=data.get("http_headers", {}).get("Content-Type"),
                    ext=ext,
                )
            )

        for entry in data.get("thumbnails") or []:
            if isinstance(entry, dict) and isinstance(entry.get("url"), str):
                media.append(MediaItem(kind="photo", url=entry["url"], thumbnail_url=entry["url"]))

        return XPostData(
            post_id=normalized.post_id,
            canonical_url=normalized.canonical_url,
            author_handle=data.get("uploader_id"),
            author_name=data.get("uploader"),
            text=(data.get("description") or "").strip(),
            media=media,
            raw_meta=data,
        )

