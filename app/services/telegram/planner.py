from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from app.services.xextract.models import MediaItem, XPostData
from app.utils.text import CAPTION_LIMIT, MESSAGE_LIMIT, build_footer_html, combine_text_and_footer, split_text_with_footer

PlanAction = Literal["message", "photo", "video", "animation", "document", "media_group"]


@dataclass(slots=True)
class PlanItem:
    action: PlanAction
    media: list[MediaItem] = field(default_factory=list)
    text: str | None = None


@dataclass(slots=True)
class TelegramSendPlan:
    items: list[PlanItem]
    cache_kind: str
    caption_mode: str


class TelegramSendPlanner:
    def build(self, post: XPostData) -> TelegramSendPlan:
        footer = build_footer_html(post.canonical_url)
        full_text = combine_text_and_footer(post.text, footer) if not post.media else ""

        if not post.media:
            chunks = split_text_with_footer(post.text, footer, limit=MESSAGE_LIMIT)
            return TelegramSendPlan(
                items=[PlanItem(action="message", text=chunk) for chunk in chunks],
                cache_kind="text",
                caption_mode="text_only",
            )

        caption = combine_text_and_footer(post.text, footer)
        caption_fits = len(caption) <= CAPTION_LIMIT
        text_tail = [] if caption_fits else split_text_with_footer(post.text, footer, limit=MESSAGE_LIMIT)

        plan_items: list[PlanItem] = []
        media = post.media
        if len(media) == 1:
            only = media[0]
            plan_items.append(
                PlanItem(
                    action=only.kind if only.kind in {"photo", "video", "animation"} else "document",
                    media=[only],
                    text=caption if caption_fits else None,
                )
            )
            plan_items.extend(PlanItem(action="message", text=chunk) for chunk in text_tail)
            return TelegramSendPlan(
                items=plan_items,
                cache_kind=only.kind,
                caption_mode="caption" if caption_fits else "tail_text",
            )

        album_candidates = [item for item in media if item.kind in {"photo", "video"}]
        singles = [item for item in media if item.kind not in {"photo", "video"}]
        if len(album_candidates) >= 2:
            plan_items.append(PlanItem(action="media_group", media=album_candidates, text=caption if caption_fits else None))
        else:
            for item in album_candidates:
                plan_items.append(PlanItem(action=item.kind, media=[item], text=caption if caption_fits else None))
                caption_fits = False

        for item in singles:
            plan_items.append(PlanItem(action=item.kind, media=[item], text=caption if caption_fits and not plan_items else None))
            caption_fits = False

        if text_tail:
            plan_items.extend(PlanItem(action="message", text=chunk) for chunk in text_tail)

        return TelegramSendPlan(
            items=plan_items,
            cache_kind="mixed" if singles else "album",
            caption_mode="caption" if not text_tail else "tail_text",
        )

