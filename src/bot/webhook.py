"""POST /webhook route handler.

Receives release payloads, validates auth, resolves the project to channel IDs
via ChannelRouter, and fans out sends to all configured Telegram channels in parallel.
"""
import asyncio

import httpx
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from bot.auth import require_auth
from bot.config import Settings, get_settings
from bot.router import ChannelRouter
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
    """Handle a release notification and fan out to all configured channels.

    Resolves the project name via ChannelRouter, then sends in parallel using
    asyncio.gather.  Per-channel results are included in the response body.

    Returns:
        200 JSON {"ok": true,  "detail": "Sent to N/M channels", "results": [...]}
            if at least one channel send succeeded.
        404 JSON {"ok": false, "detail": "Unknown project: 'X'"}
            if the project name is not in the routing config (T-02-02: no channel IDs
            or other project names are leaked in the 404 response).
        500 JSON {"ok": false, "detail": "Sent to 0/M channels", "results": [...]}
            if every channel send failed.
    """
    channel_router = ChannelRouter(settings.routing_config_path)

    try:
        channels = channel_router.resolve(payload.project)
    except KeyError as exc:
        return JSONResponse(
            content={"ok": False, "detail": exc.args[0]},
            status_code=404,
        )

    text = f"{payload.project} v{payload.version}\n\n{payload.message}"

    async def send_to_channel(chat_id: str) -> dict:
        """Send to a single channel; catch all exceptions for best-effort fanout."""
        try:
            async with httpx.AsyncClient() as http_client:
                sender = TelegramSender(
                    bot_token=settings.telegram_bot_token,
                    http_client=http_client,
                )
                await sender.send_message(chat_id=chat_id, text=text)
            return {"channel": chat_id, "ok": True}
        except httpx.HTTPStatusError as exc:
            # Do not expose str(exc) — httpx embeds the full request URL including the bot token
            return {"channel": chat_id, "ok": False, "error": f"Telegram API error: HTTP {exc.response.status_code}"}
        except Exception as exc:  # noqa: BLE001  # T-02-03: no stack traces in response
            return {"channel": chat_id, "ok": False, "error": str(exc)}

    results = await asyncio.gather(*[send_to_channel(cid) for cid in channels])
    succeeded = sum(1 for r in results if r["ok"])
    total = len(channels)

    if succeeded > 0:
        return JSONResponse(
            content={
                "ok": True,
                "detail": f"Sent to {succeeded}/{total} channels",
                "results": list(results),
            },
            status_code=200,
        )

    return JSONResponse(
        content={
            "ok": False,
            "detail": f"Sent to 0/{total} channels",
            "results": list(results),
        },
        status_code=500,
    )
