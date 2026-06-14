"""Integration tests for per-project template override in POST /webhook (Phase 03-02 TDD)."""
import pytest
from unittest.mock import AsyncMock, patch

VALID_HEADERS = {
    "Authorization": "Bearer test-secret",
    "Content-Type": "application/json",
}


# ---------------------------------------------------------------------------
# Test 1: Custom template applied when resolve() returns non-None template
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_custom_template_applied_when_resolve_returns_template(client):
    """POST /webhook — resolve returns custom template → send_message uses custom template."""
    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender:
        mock_router_instance = MockRouter.return_value
        # Dict-form: returns (channels, template)
        mock_router_instance.resolve.return_value = (["chan1"], "{project} {version}")
        mock_sender_instance = MockSender.return_value
        mock_sender_instance.send_message = AsyncMock(
            return_value={"ok": True, "result": {"message_id": 1}}
        )

        response = await client.post(
            "/webhook",
            headers=VALID_HEADERS,
            json={"project": "myapp", "version": "2.0.0", "message": "Bugfixes"},
        )

    assert response.status_code == 200
    call_args = mock_sender_instance.send_message.call_args
    text = call_args.kwargs.get("text") or call_args[1].get("text") or call_args[0][1]
    # Custom template "{project} {version}" → "myapp 2.0.0"
    assert text == "myapp 2.0.0"
    # DEFAULT_TEMPLATE would contain notes section; custom template must NOT have it
    assert "Bugfixes" not in text


# ---------------------------------------------------------------------------
# Test 2: DEFAULT_TEMPLATE applied when resolve() returns template=None
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_default_template_applied_when_resolve_returns_none_template(client):
    """POST /webhook — resolve returns template=None → send_message uses DEFAULT_TEMPLATE."""
    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.return_value = (["chan1"], None)
        mock_sender_instance = MockSender.return_value
        mock_sender_instance.send_message = AsyncMock(
            return_value={"ok": True, "result": {"message_id": 2}}
        )

        response = await client.post(
            "/webhook",
            headers=VALID_HEADERS,
            json={"project": "myapp", "version": "1.0.0", "message": "Initial release"},
        )

    assert response.status_code == 200
    call_args = mock_sender_instance.send_message.call_args
    text = call_args.kwargs.get("text") or call_args[1].get("text") or call_args[0][1]
    # DEFAULT_TEMPLATE: "{project} v{version}\n\n{notes}\n\n{artifact_links}"
    assert "myapp v1.0.0" in text
    assert "Initial release" in text


# ---------------------------------------------------------------------------
# Test 3: Custom template with {artifact_links} + artifacts in payload
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_custom_template_with_artifact_links_placeholder(client):
    """POST /webhook — custom template with {artifact_links} + artifacts → anchor tag in text."""
    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.return_value = (
            ["chan1"],
            "{project} {version}\n{artifact_links}",
        )
        mock_sender_instance = MockSender.return_value
        mock_sender_instance.send_message = AsyncMock(
            return_value={"ok": True, "result": {"message_id": 3}}
        )

        response = await client.post(
            "/webhook",
            headers=VALID_HEADERS,
            json={
                "project": "myapp",
                "version": "3.0.0",
                "message": "Notes",
                "artifacts": [{"name": "Linux", "url": "https://example.com/linux"}],
            },
        )

    assert response.status_code == 200
    call_args = mock_sender_instance.send_message.call_args
    text = call_args.kwargs.get("text") or call_args[1].get("text") or call_args[0][1]
    assert "myapp 3.0.0" in text
    assert '<a href="https://example.com/linux">Linux</a>' in text
