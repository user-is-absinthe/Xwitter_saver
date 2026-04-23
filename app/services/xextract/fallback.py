from __future__ import annotations

import logging

from app.config import settings
from app.services.xextract.base import XPostExtractor
from app.services.xextract.models import XPostData
from app.services.xextract.ytdlp_extractor import YtDlpXPostExtractor

logger = logging.getLogger(__name__)


class FallbackXPostExtractor:
    def __init__(self, primary: XPostExtractor, fallback: XPostExtractor | None = None) -> None:
        self.primary = primary
        self.fallback = fallback if settings.FEATURE_YTDLP_FALLBACK else None
        self.name = "html+yt-dlp" if self.fallback else getattr(primary, "name", "html")

    async def extract(self, url: str) -> XPostData:
        try:
            return await self.primary.extract(url)
        except Exception:
            if self.fallback is None:
                raise
            logger.exception("Primary extractor failed, trying yt-dlp fallback")
            return await self.fallback.extract(url)


def build_default_extractor(primary: XPostExtractor) -> FallbackXPostExtractor:
    return FallbackXPostExtractor(primary=primary, fallback=YtDlpXPostExtractor())

