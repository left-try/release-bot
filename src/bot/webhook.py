"""POST /webhook route handler.

Receives release payloads, validates auth, resolves the project to channel IDs
via ChannelRouter, and fans out sends to all configured Telegram channels in parallel.
"""
import asyncio
import json

import httpx
from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from bot.auth import require_auth
from bot.config import Settings, get_settings
from bot.formatter import ReleasePayload, format_commits_fallback, format_release
from bot.llm import LLMService
from bot.router import ChannelRouter, ProjectRoute
from bot.telegram import TelegramSender, is_image_filename


router = APIRouter()


@router.post("/webhook", dependencies=[Depends(require_auth)])
async def handle_webhook(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> JSONResponse:
    """Handle a release notification and fan out to all configured channels.

    Resolves the project name via ChannelRouter, then sends in parallel using
    asyncio.gather. Per-channel results are included in the response body.

    Returns:
        200 JSON {"ok": true,  "detail": "Sent to N/M channels", "results": [...]}
            if at least one channel send succeeded.
        404 JSON {"ok": false, "detail": "Unknown project: 'X'"}
            if the project name is not in the routing config (T-02-02: no channel IDs
            or other project names are leaked in the 404 response).
        422 JSON {"ok": false, "detail": ...}
            if the payload is invalid or missing required fields.
        500 JSON {"ok": false, "detail": "Sent to 0/M channels", "results": [...]}
            if every channel send failed.
    """
    content_type = request.headers.get("content-type", "")
    uploaded_file_tuple: tuple[str, bytes] | None = None

    if content_type.startswith("multipart/form-data") or content_type.startswith("application/x-www-form-urlencoded"):
        form = await request.form()
        project = form.get("project")
        version = form.get("version")
        message = form.get("message")
        commits = form.get("commits")
        attachment_url = form.get("attachment_url")
        artifacts_raw = form.get("artifacts")
        artifacts = []
        if artifacts_raw:
            if isinstance(artifacts_raw, str):
                try:
                    artifacts = json.loads(artifacts_raw)
                except Exception:
                    artifacts = []
            elif isinstance(artifacts_raw, list):
                artifacts = artifacts_raw

        attachment_field = form.get("attachment")
        if attachment_field and hasattr(attachment_field, "read"):
            content = await attachment_field.read()
            if content:
                filename = getattr(attachment_field, "filename", None) or "attachment"
                uploaded_file_tuple = (filename, content)

        raw_payload = {
            "project": project,
            "version": version,
            "message": message,
            "commits": commits,
            "artifacts": artifacts,
        }
        if attachment_url:
            raw_payload["attachment_url"] = attachment_url
        try:
            payload = ReleasePayload.model_validate(raw_payload)
        except ValidationError as exc:
            return JSONResponse(content={"ok": False, "detail": exc.errors()}, status_code=422)
    else:
        try:
            body = await request.json()
        except Exception:
            return JSONResponse(content={"ok": False, "detail": "Malformed JSON payload"}, status_code=422)
        try:
            payload = ReleasePayload.model_validate(body)
        except ValidationError as exc:
            return JSONResponse(content={"ok": False, "detail": exc.errors()}, status_code=422)

    channel_router = ChannelRouter(settings.routing_config_path)

    try:
        channels, template = channel_router.resolve(payload.project)
    except KeyError as exc:
        return JSONResponse(
            content={"ok": False, "detail": exc.args[0]},
            status_code=404,
        )

    llm_config = None
    try:
        route = channel_router.get_route(payload.project)
        if isinstance(route, ProjectRoute):
            llm_config = route.llm
    except Exception:
        llm_config = None

    # Process commits with LLM or fallback if provided
    if payload.commits:
        if llm_config and not llm_config.enabled:
            notes = format_commits_fallback(payload.commits)
        elif settings.openai_api_key:
            llm_service = LLMService(
                api_key=settings.openai_api_key,
                default_model=settings.openai_model,
                base_url=settings.openai_base_url,
            )
            notes = await llm_service.generate_release_notes(
                commits=payload.commits,
                prompt=llm_config.prompt if llm_config else None,
                system_prompt=llm_config.system if llm_config else None,
                model=llm_config.model if llm_config else None,
            )
        else:
            notes = format_commits_fallback(payload.commits)

        if payload.message and payload.message.strip():
            payload.message = f"{payload.message.strip()}\n\n{notes}"
        else:
            payload.message = notes

    text = format_release(payload, template=template) if template is not None else format_release(payload)

    attachment_target = None
    is_image = False
    if uploaded_file_tuple is not None:
        attachment_target = uploaded_file_tuple
        is_image = is_image_filename(uploaded_file_tuple[0])
    elif payload.attachment_url:
        attachment_target = payload.attachment_url
        is_image = is_image_filename(payload.attachment_url)

    async def send_to_channel(chat_id: str) -> dict:
        """Send to a single channel; catch all exceptions for best-effort fanout."""
        try:
            async with httpx.AsyncClient() as http_client:
                sender = TelegramSender(
                    bot_token=settings.telegram_bot_token,
                    http_client=http_client,
                )
                if attachment_target is not None:
                    if len(text) <= 1024:
                        caption = text
                        overflow = None
                    else:
                        caption = text[:1020] + "..."
                        overflow = text[1020:]

                    if is_image:
                        await sender.send_photo(chat_id=chat_id, photo=attachment_target, caption=caption)
                    else:
                        await sender.send_document(chat_id=chat_id, document=attachment_target, caption=caption)

                    if overflow:
                        await sender.send_message(chat_id=chat_id, text=overflow)
                else:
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
