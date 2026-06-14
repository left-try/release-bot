"""FastAPI application factory.

Usage:
    uvicorn bot.main:app --host 0.0.0.0 --port 8080
"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from bot.config import get_settings
from bot.router import ChannelRouter
from bot.webhook import router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Validate required settings at startup.

    Calling get_settings() here forces pydantic-settings to parse the
    environment immediately. If any required variable is absent, a
    ValidationError is raised before uvicorn marks startup as complete
    and the process exits non-zero — satisfying the DEPLOY-03 constraint.
    """
    settings = get_settings()
    ChannelRouter(settings.routing_config_path)
    yield


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance.

    Returns:
        Configured FastAPI app with the /webhook route registered.
    """
    application = FastAPI(title="TG Release Bot", lifespan=lifespan)
    application.include_router(router)

    @application.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        """Return all HTTP exceptions as {"ok": false, "detail": "..."} JSON.

        Ensures the contract documented in SKELETON.md is met: all responses —
        including auth errors — use the {"ok": bool, "detail": str} shape.
        """
        return JSONResponse(
            content={"ok": False, "detail": exc.detail},
            status_code=exc.status_code,
            headers=dict(exc.headers) if exc.headers else None,
        )

    return application


# Module-level instance for uvicorn: uvicorn bot.main:app
app = create_app()
