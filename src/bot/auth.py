"""Authentication dependency for FastAPI routes.

Provides require_auth — a FastAPI dependency that validates the
Authorization: Bearer <token> header using a timing-safe comparison.
"""
import secrets

from fastapi import Depends, HTTPException, Request

from bot.config import Settings, get_settings


async def require_auth(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> None:
    """FastAPI dependency that enforces Bearer token authentication.

    Raises HTTPException(401) when:
    - The Authorization header is absent.
    - The header does not start with "Bearer ".
    - The supplied token does not match WEBHOOK_SECRET.

    Uses secrets.compare_digest for timing-safe comparison — never == on
    secret strings to prevent timing-oracle attacks.
    """
    auth_header = request.headers.get("Authorization")
    if not auth_header:
        raise HTTPException(
            status_code=401,
            detail="Unauthorized",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Unauthorized",
            headers={"WWW-Authenticate": "Bearer"},
        )

    provided_token = auth_header[len("Bearer "):]

    # Timing-safe comparison — never use == for secret strings
    if not secrets.compare_digest(
        provided_token.encode(),
        settings.webhook_secret.encode(),
    ):
        raise HTTPException(
            status_code=401,
            detail="Unauthorized",
            headers={"WWW-Authenticate": "Bearer"},
        )
