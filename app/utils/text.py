from __future__ import annotations

from html import escape


CAPTION_LIMIT = 1024
MESSAGE_LIMIT = 4096


def build_footer_html(url: str) -> str:
    safe_url = escape(url, quote=True)
    return f'<a href="{safe_url}">From Twitter/X</a>'


def combine_text_and_footer(text: str, footer_html: str) -> str:
    clean_text = text.strip()
    return footer_html if not clean_text else f"{clean_text}\n\n{footer_html}"


def split_plain_text(text: str, limit: int = MESSAGE_LIMIT) -> list[str]:
    cleaned = text.strip()
    if not cleaned:
        return []
    if len(cleaned) <= limit:
        return [cleaned]

    chunks: list[str] = []
    remaining = cleaned
    while remaining:
        if len(remaining) <= limit:
            chunks.append(remaining)
            break

        split_at = remaining.rfind("\n", 0, limit + 1)
        if split_at < limit // 2:
            split_at = remaining.rfind(" ", 0, limit + 1)
        if split_at < limit // 2:
            split_at = limit

        chunks.append(remaining[:split_at].rstrip())
        remaining = remaining[split_at:].lstrip()
    return [chunk for chunk in chunks if chunk]


def split_text_with_footer(text: str, footer_html: str, limit: int = MESSAGE_LIMIT) -> list[str]:
    base_chunks = split_plain_text(text, limit=limit)
    if not base_chunks:
        return [footer_html]

    tail = combine_text_and_footer(base_chunks[-1], footer_html)
    if len(tail) <= limit:
        base_chunks[-1] = tail
        return base_chunks

    footer_chunks = split_plain_text(text, limit=limit - len("\n\n" + footer_html))
    if not footer_chunks:
        return [footer_html]
    footer_chunks[-1] = combine_text_and_footer(footer_chunks[-1], footer_html)
    return footer_chunks

