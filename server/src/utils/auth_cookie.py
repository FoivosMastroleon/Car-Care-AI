from fastapi import Response

from src.config import settings

REFRESH_COOKIE_NAME = "refresh_token"
REFRESH_COOKIE_PATH = "/api/auth"


def _cookie_options() -> dict:
    return {
        "path": REFRESH_COOKIE_PATH,
        "httponly": True,
        "secure": settings.ENVIRONMENT == "production",
        "samesite": "strict",
    }


def set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=token,
        max_age=settings.REFRESH_TOKEN_EXPIRATION_DAYS * 24 * 60 * 60,
        **_cookie_options(),
    )


def clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(key=REFRESH_COOKIE_NAME, **_cookie_options())
