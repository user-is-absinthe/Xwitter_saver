from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import urlparse

import httpx

from app.config import settings


class MediaDownloader:
    def __init__(self) -> None:
        self._client = httpx.AsyncClient(timeout=settings.X_HTTP_TIMEOUT, follow_redirects=True)

    async def aclose(self) -> None:
        await self._client.aclose()

    async def download(self, url: str) -> Path:
        settings.TEMP_DIR.mkdir(parents=True, exist_ok=True)
        filename = Path(urlparse(url).path).name or "x-media.bin"
        target = settings.TEMP_DIR / filename
        response = await self._client.get(url)
        response.raise_for_status()
        target.write_bytes(response.content)
        return target

    def cleanup(self, path: Path) -> None:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass

