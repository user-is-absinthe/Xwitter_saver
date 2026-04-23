from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent


@dataclass(slots=True, frozen=True)
class Settings:
    BOT_TOKEN: str = "123456:replace-me"
    DATABASE_URL: str = "sqlite+aiosqlite:///./bot.db"
    CACHE_CHAT_ID: int = -1001234567890
    LOG_LEVEL: str = "INFO"
    X_HTTP_TIMEOUT: float = 20.0
    X_HTTP_RETRIES: int = 3
    FEATURE_YTDLP_FALLBACK: bool = True
    FEATURE_DIRECT_URL_SEND: bool = True
    TEMP_DIR: Path = BASE_DIR / "tmp"
    USER_AGENT: str = (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36"
    )
    CACHE_REBUILD_ON_BROKEN: bool = True
    CACHE_WAIT_SECONDS: float = 10.0
    CACHE_WAIT_POLL_INTERVAL: float = 0.5


settings = Settings()

