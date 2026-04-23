from app.models.cached_post import CachedPost
from app.services.cache.cache_service import CacheService
from app.services.telegram.sender import CacheSendResult
from app.services.telegram.planner import TelegramSendPlan, PlanItem
from app.services.xextract.models import XPostData


class FakeExtractor:
    def __init__(self) -> None:
        self.calls = 0
        self.name = "fake"

    async def extract(self, url: str) -> XPostData:
        self.calls += 1
        return XPostData(
            post_id="123",
            canonical_url=url,
            author_handle="user",
            author_name="User",
            text="hello",
            media=[],
        )


class FakePlanner:
    def build(self, post: XPostData) -> TelegramSendPlan:
        return TelegramSendPlan(items=[PlanItem(action="message", text="hello")], cache_kind="text", caption_mode="text_only")


class FakeSender:
    async def send_plan(self, cache_chat_id: int, plan: TelegramSendPlan) -> CacheSendResult:
        return CacheSendResult(
            cache_chat_id=cache_chat_id,
            cache_message_ids=[101],
            first_message_id=101,
            cache_kind=plan.cache_kind,
            caption_mode=plan.caption_mode,
        )


async def test_cache_hit_and_miss(session_factory) -> None:
    extractor = FakeExtractor()
    async with session_factory() as session:
        service = CacheService(session, extractor=extractor, planner=FakePlanner(), cache_sender=FakeSender())
        first, first_hit = await service.get_or_build(
            x_post_id="123",
            original_url="https://x.com/u/status/123",
            normalized_url="https://x.com/u/status/123",
        )
        second, second_hit = await service.get_or_build(
            x_post_id="123",
            original_url="https://x.com/u/status/123",
            normalized_url="https://x.com/u/status/123",
        )

        assert isinstance(first, CachedPost)
        assert first_hit is False
        assert second_hit is True
        assert extractor.calls == 1
        assert second.cache_message_ids == "[101]"

