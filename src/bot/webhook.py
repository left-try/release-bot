"""POST /webhook route handler.

Receives release payloads, validates auth, and sends a Telegram message.
"""
import httpx
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from bot.auth import require_auth
from bot.config import Settings, get_settings
from bot.telegram import TelegramSender


class ReleasePayload(BaseModel):
    """Schema for incoming release notification payload."""

    project: str
    version: str
    message: str


router = APIRouter()


@router.post("/webhook", dependencies=[Depends(require_auth)])
async def handle_webhook(
    payload: ReleasePayload,
    settings: Settings = Depends(get_settings),
) -> JSONResponse:
    """Handle a release notification and forward it to Telegram.

    Requires a valid Bearer token in the Authorization header (enforced by
    the require_auth dependency, which runs before this handler).

    Returns:
        200 JSON {"ok": true,  "detail": "Message sent to Telegram"}
        500 JSON {"ok": false, "detail": "<error description>"}
    """
    text = f"{payload.project} v{payload.version}\n\n{payload.message}"

    try:
        async with httpx.AsyncClient() as http_client:
            sender = TelegramSender(
                bot_token=settings.telegram_bot_token,
                http_client=http_client,
            )
            await sender.send_message(
                chat_id=settings.telegram_chat_id,
                text=text,
            )
        return JSONResponse(
            content={"ok": True, "detail": "Message sent to Telegram"},
            status_code=200,
        )
    except Exception as exc:  # noqa: BLE001
        return JSONResponse(
            content={"ok": False, "detail": str(exc)},
            status_code=500,
        )
