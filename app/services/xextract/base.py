from __future__ import annotations

from typing import Protocol

from app.services.xextract.models import XPostData


class XPostExtractor(Protocol):
    async def extract(self, url: str) -> XPostData: ...

