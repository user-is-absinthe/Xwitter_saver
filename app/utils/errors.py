class AppError(Exception):
    """Base application error."""


class InvalidXUrlError(AppError):
    """Raised when provided URL is not a valid X/Twitter post."""


class ExtractionError(AppError):
    """Raised when X/Twitter extraction fails."""


class DeliveryError(AppError):
    """Raised when Telegram delivery fails."""


class CacheBrokenError(AppError):
    """Raised when cached Telegram messages became unusable."""

