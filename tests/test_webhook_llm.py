"""Integration tests for POST /webhook with commits and LLM release notes."""
import pytest
from unittest.mock import AsyncMock, patch
from bot.router import ChannelRouter, ProjectRoute, LLMConfig

VALID_HEADERS = {
    "Authorization": "Bearer test-secret",
    "Content-Type": "application/json",
}


@pytest.mark.asyncio
async def test_webhook_with_commits_fallback_when_no_api_key(client):
    """POST /webhook with commits uses fallback list when OPENAI_API_KEY is not set."""
    payload = {
        "project": "my-app",
        "version": "1.0.0",
        "commits": "- feat: awesome feature\n- fix: bug",
    }
    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.return_value = (["-100123"], None)
        mock_router_instance.get_route.return_value = ProjectRoute(
            channels=["-100123"],
            template=None,
            llm=None,
        )
        mock_sender_instance = MockSender.return_value
        mock_sender_instance.send_message = AsyncMock(return_value={"ok": True})

        response = await client.post("/webhook", headers=VALID_HEADERS, json=payload)

    assert response.status_code == 200
    assert response.json()["ok"] is True
    # Verify Telegram received message containing fallback bullet points
    sent_text = mock_sender_instance.send_message.call_args.kwargs["text"]
    assert "- feat: awesome feature" in sent_text
    assert "- fix: bug" in sent_text


@pytest.mark.asyncio
async def test_webhook_with_commits_and_llm(client, monkeypatch):
    """POST /webhook with commits invokes LLMService when OPENAI_API_KEY is set."""
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-key")
    from bot.config import get_settings
    get_settings.cache_clear()

    payload = {
        "project": "my-app",
        "version": "2.0.0",
        "commits": "- feat: added chat",
    }
    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender, \
         patch("bot.webhook.LLMService") as MockLLM:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.return_value = (["-100123"], None)
        mock_router_instance.get_route.return_value = ProjectRoute(
            channels=["-100123"],
            template=None,
            llm=LLMConfig(enabled=True, prompt="Friendly prompt"),
        )
        mock_sender_instance = MockSender.return_value
        mock_sender_instance.send_message = AsyncMock(return_value={"ok": True})

        mock_llm_instance = MockLLM.return_value
        mock_llm_instance.generate_release_notes = AsyncMock(
            return_value="• Added brand new chat for everyone!"
        )

        response = await client.post("/webhook", headers=VALID_HEADERS, json=payload)

    assert response.status_code == 200
    sent_text = mock_sender_instance.send_message.call_args.kwargs["text"]
    assert "• Added brand new chat for everyone!" in sent_text


@pytest.mark.asyncio
async def test_webhook_with_commits_and_llm_disabled(client, monkeypatch):
    """POST /webhook with commits uses fallback when project has llm.enabled=false."""
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-key")
    from bot.config import get_settings
    get_settings.cache_clear()

    payload = {
        "project": "my-app",
        "version": "2.0.0",
        "commits": "- feat: added chat",
    }
    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender, \
         patch("bot.webhook.LLMService") as MockLLM:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.return_value = (["-100123"], None)
        mock_router_instance.get_route.return_value = ProjectRoute(
            channels=["-100123"],
            template=None,
            llm=LLMConfig(enabled=False),
        )
        mock_sender_instance = MockSender.return_value
        mock_sender_instance.send_message = AsyncMock(return_value={"ok": True})

        response = await client.post("/webhook", headers=VALID_HEADERS, json=payload)

    assert response.status_code == 200
    MockLLM.assert_not_called()
    sent_text = mock_sender_instance.send_message.call_args.kwargs["text"]
    assert "- feat: added chat" in sent_text


@pytest.mark.asyncio
async def test_webhook_multipart_with_commits(client):
    """POST /webhook with multipart/form-data containing commits works."""
    data = {
        "project": "my-app",
        "version": "1.0.0",
        "commits": "First commit\nSecond commit",
    }
    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.return_value = (["-100123"], None)
        mock_router_instance.get_route.return_value = ProjectRoute(
            channels=["-100123"],
            template=None,
            llm=None,
        )
        mock_sender_instance = MockSender.return_value
        mock_sender_instance.send_message = AsyncMock(return_value={"ok": True})

        response = await client.post(
            "/webhook",
            headers={"Authorization": "Bearer test-secret"},
            data=data,
        )

    assert response.status_code == 200
    sent_text = mock_sender_instance.send_message.call_args.kwargs["text"]
    assert "- First commit" in sent_text
    assert "- Second commit" in sent_text
