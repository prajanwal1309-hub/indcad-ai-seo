"""
Simple API-key authentication for the Admin API (Module 13).

Every admin router depends on `require_api_key`, which checks the
`X-API-Key` header against `settings.ADMIN_API_KEY`. This keeps the whole
platform lockable behind a single shared secret without pulling in a full
auth/user system, appropriate for a single-tenant internal automation tool.
"""
from fastapi import Header, HTTPException, status

from app.config.settings import settings


def require_api_key(x_api_key: str | None = Header(default=None, alias="X-API-Key")) -> None:
    if not settings.ADMIN_API_KEY:
        # No key configured -> auth disabled (useful for local dev only).
        return

    if not x_api_key or x_api_key != settings.ADMIN_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid X-API-Key header.",
        )
