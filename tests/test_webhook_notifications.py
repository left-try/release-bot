"""Integration tests for structured notification content in POST /webhook (Phase 03-01 TDD)."""
import pytest
from unittest.mock import AsyncMock, patch

VALID_HEADERS = {
    "Authorization": "Bearer test-secret",
    "Content-Type": "application/json",
}


# ---------------------------------------------------------------------------
# Test 1: POST with artifacts — message contains name, version, notes, anchor tag
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_post_with_artifacts_produces_formatted_message(client):
    """POST /webhook with artifacts → send_message text contains name, version, notes, anchor."""
    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.return_value = (["-100123456789"], None)
        mock_sender_instance = MockSender.return_value
        mock_sender_instance.send_message = AsyncMock(
            return_value={"ok": True, "result": {"message_id": 1}}
        )

        response = await client.post(
            "/webhook",
            headers=VALID_HEADERS,
            json={
                "project": "myapp",
                "version": "2.0.0",
                "message": "Bugfixes",
                "artifacts": [
                    {"name": "Linux binary", "url": "https://example.com/v2/app.tar.gz"}
                ],
            },
        )

    assert response.status_code == 200
    # Inspect the text argument passed to send_message
    call_args = mock_sender_instance.send_message.call_args
    text = call_args.kwargs.get("text") or call_args[1].get("text") or call_args[0][1]
    assert "myapp v2.0.0" in text
    assert "Bugfixes" in text
    assert '<a href="https://example.com/v2/app.tar.gz">Linux binary</a>' in text


# ---------------------------------------------------------------------------
# Test 2: POST without artifacts field — accepted, text has no anchor tag
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_post_without_artifacts_field_is_accepted(client):
    """POST /webhook without artifacts field → 200, text contains name/version/notes, no <a href."""
    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.return_value = (["-100123456789"], None)
        mock_sender_instance = MockSender.return_value
        mock_sender_instance.send_message = AsyncMock(
            return_value={"ok": True, "result": {"message_id": 2}}
        )

        response = await client.post(
            "/webhook",
            headers=VALID_HEADERS,
            json={
                "project": "myapp",
                "version": "1.0.0",
                "message": "Initial release",
            },
        )

    assert response.status_code == 200
    call_args = mock_sender_instance.send_message.call_args
    text = call_args.kwargs.get("text") or call_args[1].get("text") or call_args[0][1]
    assert "myapp v1.0.0" in text
    assert "Initial release" in text
    assert "<a href" not in text


# ---------------------------------------------------------------------------
# Test 3: POST with multiple artifacts — all anchor tags present
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_post_with_multiple_artifacts(client):
    """POST /webhook with multiple artifacts → send_message text contains all anchor tags."""
    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.return_value = (["-100123456789"], None)
        mock_sender_instance = MockSender.return_value
        mock_sender_instance.send_message = AsyncMock(
            return_value={"ok": True, "result": {"message_id": 3}}
        )

        response = await client.post(
            "/webhook",
            headers=VALID_HEADERS,
            json={
                "project": "myapp",
                "version": "3.0",
                "message": "Multi-platform release",
                "artifacts": [
                    {"name": "Linux", "url": "https://example.com/linux"},
                    {"name": "macOS", "url": "https://example.com/mac"},
                ],
            },
        )

    assert response.status_code == 200
    call_args = mock_sender_instance.send_message.call_args
    text = call_args.kwargs.get("text") or call_args[1].get("text") or call_args[0][1]
    assert '<a href="https://example.com/linux">Linux</a>' in text
    assert '<a href="https://example.com/mac">macOS</a>' in text


# ---------------------------------------------------------------------------
# Test 4: HTML injection in project name is escaped
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_html_injection_in_project_name_is_escaped(client):
    """POST /webhook with HTML in project name → literal HTML tags are escaped in message."""
    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.return_value = (["-100123456789"], None)
        mock_sender_instance = MockSender.return_value
        mock_sender_instance.send_message = AsyncMock(
            return_value={"ok": True, "result": {"message_id": 4}}
        )

        response = await client.post(
            "/webhook",
            headers=VALID_HEADERS,
            json={
                "project": "<script>alert(1)</script>",
                "version": "1.0",
                "message": "x",
            },
        )

    assert response.status_code == 200
    call_args = mock_sender_instance.send_message.call_args
    text = call_args.kwargs.get("text") or call_args[1].get("text") or call_args[0][1]
    assert "<script>" not in text
    assert "&lt;script&gt;" in text
