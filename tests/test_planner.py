from app.services.telegram.planner import TelegramSendPlanner
from app.services.xextract.models import MediaItem, XPostData


def test_planner_uses_caption_for_single_photo() -> None:
    planner = TelegramSendPlanner()
    post = XPostData(
        post_id="1",
        canonical_url="https://x.com/user/status/1",
        author_handle="user",
        author_name="User",
        text="Short text",
        media=[MediaItem(kind="photo", url="https://cdn.example.com/photo.jpg")],
    )

    plan = planner.build(post)
    assert plan.caption_mode == "caption"
    assert len(plan.items) == 1
    assert plan.items[0].action == "photo"
    assert "From Twitter/X" in (plan.items[0].text or "")


def test_planner_sends_media_then_text_for_long_caption() -> None:
    planner = TelegramSendPlanner()
    long_text = "A" * 1500
    post = XPostData(
        post_id="2",
        canonical_url="https://x.com/user/status/2",
        author_handle="user",
        author_name="User",
        text=long_text,
        media=[MediaItem(kind="photo", url="https://cdn.example.com/photo.jpg")],
    )

    plan = planner.build(post)
    assert plan.caption_mode == "tail_text"
    assert plan.items[0].action == "photo"
    assert plan.items[0].text is None
    assert all(item.action == "message" for item in plan.items[1:])

