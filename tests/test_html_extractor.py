from pathlib import Path

from app.services.xextract.html_extractor import HtmlXPostExtractor


def test_extract_from_html_fixture() -> None:
    fixture = Path(__file__).parent / "fixtures" / "html" / "tweet_with_images.html"
    html = fixture.read_text(encoding="utf-8")
    extractor = HtmlXPostExtractor()
    post = extractor.extract_from_html("https://x.com/testuser/status/1234567890", html)

    assert post.post_id == "1234567890"
    assert post.author_handle == "testuser"
    assert post.author_name == "Test User"
    assert "Hello from fixture" in post.text
    assert len(post.media) >= 2

