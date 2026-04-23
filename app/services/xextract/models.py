from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


MediaKind = Literal["photo", "video", "animation"]


@dataclass(slots=True)
class MediaItem:
    kind: MediaKind
    url: str
    thumbnail_url: str | None = None
    width: int | None = None
    height: int | None = None
    duration: int | None = None
    mime_type: str | None = None
    ext: str | None = None


@dataclass(slots=True)
class XPostData:
    post_id: str
    canonical_url: str
    author_handle: str | None
    author_name: str | None
    text: str
    media: list[MediaItem] = field(default_factory=list)
    raw_meta: dict[str, Any] | None = None

