"""FastAPI application factory.

Usage:
    uvicorn bot.main:app --host 0.0.0.0 --port 8080
"""
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from bot.webhook import router


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance.

    Returns:
        Configured FastAPI app with the /webhook route registered.
    """
    application = FastAPI(title="TG Release Bot")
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
