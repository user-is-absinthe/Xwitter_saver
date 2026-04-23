from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlparse

from app.utils.errors import InvalidXUrlError


POST_PATH_RE = re.compile(
    r"^/(?:(?P<user>[^/]+)/)?status/(?P<post_id>\d+)(?:/.*)?$|^/i/web/status/(?P<alt_post_id>\d+)(?:/.*)?$"
)


@dataclass(slots=True, frozen=True)
class NormalizedXUrl:
    original_url: str
    normalized_url: str
    canonical_url: str
    post_id: str
    username: str | None


def extract_first_x_url(text: str) -> str | None:
    match = re.search(r"https?://[^\s]+", text)
    return match.group(0) if match else None


def normalize_x_url(raw_url: str) -> NormalizedXUrl:
    candidate = raw_url.strip().strip("<>")
    parsed = urlparse(candidate)
    if parsed.scheme not in {"http", "https"}:
        raise InvalidXUrlError("Нужна полная ссылка вида https://x.com/.../status/123.")
    host = parsed.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    if host.startswith("mobile."):
        host = host[7:]
    if host not in {"x.com", "twitter.com"}:
        raise InvalidXUrlError("Ссылка должна вести на x.com или twitter.com.")

    path = parsed.path.rstrip("/")
    match = POST_PATH_RE.fullmatch(path)
    if not match:
        raise InvalidXUrlError("Ссылка должна вести на конкретный пост вида /status/<id>.")

    username = match.group("user")
    post_id = match.group("post_id") or match.group("alt_post_id")
    if username:
        normalized_url = f"https://x.com/{username}/status/{post_id}"
        canonical_url = normalized_url
    else:
        normalized_url = f"https://x.com/i/web/status/{post_id}"
        canonical_url = normalized_url
    return NormalizedXUrl(
        original_url=raw_url,
        normalized_url=normalized_url,
        canonical_url=canonical_url,
        post_id=post_id,
        username=username,
    )
