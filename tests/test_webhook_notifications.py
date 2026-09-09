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


# ---------------------------------------------------------------------------
# Test 5: POST with image attachment_url calls send_photo with caption
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_post_with_image_attachment_url_calls_send_photo(client):
    """POST /webhook with image attachment_url calls send_photo with formatted text as caption."""
    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.return_value = (["-100123456789"], None)
        mock_sender_instance = MockSender.return_value
        mock_sender_instance.send_photo = AsyncMock(
            return_value={"ok": True, "result": {"message_id": 5}}
        )

        response = await client.post(
            "/webhook",
            headers=VALID_HEADERS,
            json={
                "project": "myapp",
                "version": "1.0.0",
                "message": "New Release",
                "attachment_url": "https://example.com/banner.png",
            },
        )

    assert response.status_code == 200
    mock_sender_instance.send_photo.assert_called_once()
    mock_sender_instance.send_message.assert_not_called()
    call_args = mock_sender_instance.send_photo.call_args
    assert call_args.kwargs["photo"] == "https://example.com/banner.png"
    assert "myapp v1.0.0" in call_args.kwargs["caption"]
    assert "New Release" in call_args.kwargs["caption"]


# ---------------------------------------------------------------------------
# Test 6: POST with non-image attachment_url calls send_document with caption
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_post_with_document_attachment_url_calls_send_document(client):
    """POST /webhook with non-image attachment_url calls send_document with formatted caption."""
    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.return_value = (["-100123456789"], None)
        mock_sender_instance = MockSender.return_value
        mock_sender_instance.send_document = AsyncMock(
            return_value={"ok": True, "result": {"message_id": 6}}
        )

        response = await client.post(
            "/webhook",
            headers=VALID_HEADERS,
            json={
                "project": "myapp",
                "version": "1.0.0",
                "message": "New Release",
                "attachment_url": "https://example.com/build.tar.gz",
            },
        )

    assert response.status_code == 200
    mock_sender_instance.send_document.assert_called_once()
    mock_sender_instance.send_message.assert_not_called()
    call_args = mock_sender_instance.send_document.call_args
    assert call_args.kwargs["document"] == "https://example.com/build.tar.gz"
    assert "myapp v1.0.0" in call_args.kwargs["caption"]


# ---------------------------------------------------------------------------
# Test 7: POST multipart with uploaded image file calls send_photo
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_post_multipart_image_file_calls_send_photo(client):
    """POST /webhook multipart with image attachment file calls send_photo."""
    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.return_value = (["-100123456789"], None)
        mock_sender_instance = MockSender.return_value
        mock_sender_instance.send_photo = AsyncMock(
            return_value={"ok": True, "result": {"message_id": 7}}
        )

        files = {"attachment": ("screenshot.jpg", b"fake-jpeg-data", "image/jpeg")}
        data = {
            "project": "myapp",
            "version": "1.5.0",
            "message": "Look at new UI",
        }
        headers = {"Authorization": "Bearer test-secret"}

        response = await client.post("/webhook", headers=headers, data=data, files=files)

    assert response.status_code == 200
    mock_sender_instance.send_photo.assert_called_once()
    call_args = mock_sender_instance.send_photo.call_args
    photo = call_args.kwargs["photo"]
    assert photo[0] == "screenshot.jpg"
    assert photo[1] == b"fake-jpeg-data"
    assert "Look at new UI" in call_args.kwargs["caption"]


# ---------------------------------------------------------------------------
# Test 8: POST multipart with uploaded binary file calls send_document
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_post_multipart_document_file_calls_send_document(client):
    """POST /webhook multipart with non-image attachment file calls send_document."""
    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.return_value = (["-100123456789"], None)
        mock_sender_instance = MockSender.return_value
        mock_sender_instance.send_document = AsyncMock(
            return_value={"ok": True, "result": {"message_id": 8}}
        )

        files = {"attachment": ("package.zip", b"fake-zip-data", "application/zip")}
        data = {
            "project": "myapp",
            "version": "1.5.0",
            "message": "Download the build",
        }
        headers = {"Authorization": "Bearer test-secret"}

        response = await client.post("/webhook", headers=headers, data=data, files=files)

    assert response.status_code == 200
    mock_sender_instance.send_document.assert_called_once()
    call_args = mock_sender_instance.send_document.call_args
    doc = call_args.kwargs["document"]
    assert doc[0] == "package.zip"
    assert doc[1] == b"fake-zip-data"
    assert "Download the build" in call_args.kwargs["caption"]


# ---------------------------------------------------------------------------
# Test 9: Long caption (> 1024 chars) is truncated with overflow sent via send_message
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_post_with_attachment_long_caption_handles_overflow(client):
    """When message exceeds 1024 chars, caption is truncated and remainder sent via send_message."""
    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.return_value = (["-100123456789"], None)
        mock_sender_instance = MockSender.return_value
        mock_sender_instance.send_document = AsyncMock(
            return_value={"ok": True, "result": {"message_id": 9}}
        )
        mock_sender_instance.send_message = AsyncMock(
            return_value={"ok": True, "result": {"message_id": 10}}
        )

        long_message = "A" * 1500
        response = await client.post(
            "/webhook",
            headers=VALID_HEADERS,
            json={
                "project": "myapp",
                "version": "1.0.0",
                "message": long_message,
                "attachment_url": "https://example.com/app.zip",
            },
        )

    assert response.status_code == 200
    mock_sender_instance.send_document.assert_called_once()
    doc_call = mock_sender_instance.send_document.call_args
    assert len(doc_call.kwargs["caption"]) <= 1024
    assert doc_call.kwargs["caption"].endswith("...")
    # Follow-up message sent with remainder
    mock_sender_instance.send_message.assert_called_once()

