from app.utils.urls import normalize_x_url


def test_normalize_x_url_variants() -> None:
    normalized = normalize_x_url("https://mobile.twitter.com/someone/status/12345?ref=abc")
    assert normalized.post_id == "12345"
    assert normalized.normalized_url == "https://x.com/someone/status/12345"


def test_normalize_x_url_without_username() -> None:
    normalized = normalize_x_url("https://x.com/i/web/status/555/photo/1")
    assert normalized.post_id == "555"
    assert normalized.normalized_url == "https://x.com/i/web/status/555"

