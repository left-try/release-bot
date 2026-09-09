"""Unit tests for config, auth, and telegram modules (Task 1 TDD)."""
import os
import secrets
import pytest
import httpx
from unittest.mock import AsyncMock, MagicMock, patch


# ---------------------------------------------------------------------------
# Settings tests
# ---------------------------------------------------------------------------

class TestSettings:
    """Verify pydantic-settings model raises ValidationError for missing vars."""

    def test_settings_missing_telegram_bot_token(self, monkeypatch):
        """Settings() without TELEGRAM_BOT_TOKEN raises ValidationError."""
        monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
        monkeypatch.delenv("ROUTING_CONFIG_PATH", raising=False)
        monkeypatch.delenv("WEBHOOK_SECRET", raising=False)
        from bot.config import get_settings, Settings
        get_settings.cache_clear()
        with pytest.raises(Exception):  # pydantic ValidationError or SettingsError
            Settings(_env_file=None)

    def test_settings_missing_routing_config_path(self, monkeypatch):
        """Settings() without ROUTING_CONFIG_PATH raises ValidationError."""
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "some-token")
        monkeypatch.delenv("ROUTING_CONFIG_PATH", raising=False)
        monkeypatch.delenv("WEBHOOK_SECRET", raising=False)
        from bot.config import get_settings, Settings
        get_settings.cache_clear()
        with pytest.raises(Exception):
            Settings(_env_file=None)

    def test_settings_missing_webhook_secret(self, monkeypatch, tmp_path):
        """Settings() without WEBHOOK_SECRET raises ValidationError."""
        config_file = tmp_path / "channels.yaml"
        config_file.write_text("projects: {}\n")
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "some-token")
        monkeypatch.setenv("ROUTING_CONFIG_PATH", str(config_file))
        monkeypatch.delenv("WEBHOOK_SECRET", raising=False)
        from bot.config import get_settings, Settings
        get_settings.cache_clear()
        with pytest.raises(Exception):
            Settings(_env_file=None)

    def test_settings_all_vars_present(self, monkeypatch, tmp_path):
        """Settings() with all required env vars succeeds."""
        config_file = tmp_path / "channels.yaml"
        config_file.write_text("projects: {}\n")
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
        monkeypatch.setenv("ROUTING_CONFIG_PATH", str(config_file))
        monkeypatch.setenv("WEBHOOK_SECRET", "test-secret")
        from bot.config import get_settings, Settings
        get_settings.cache_clear()
        s = Settings(_env_file=None)
        assert s.telegram_bot_token == "test-token"
        assert s.routing_config_path == str(config_file)
        assert s.webhook_secret == "test-secret"


# ---------------------------------------------------------------------------
# Auth tests
# ---------------------------------------------------------------------------

class TestRequireAuth:
    """Verify require_auth dependency raises 401 for bad/missing token."""

    @pytest.mark.asyncio
    async def test_valid_bearer_token_does_not_raise(self, monkeypatch, tmp_path):
        """Valid Bearer token passes without raising HTTPException."""
        config_file = tmp_path / "channels.yaml"
        config_file.write_text("projects: {}\n")
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
        monkeypatch.setenv("ROUTING_CONFIG_PATH", str(config_file))
        monkeypatch.setenv("WEBHOOK_SECRET", "correct-secret")
        from bot.config import get_settings, Settings
        get_settings.cache_clear()

        from bot.auth import require_auth
        request = MagicMock()
        request.headers = {"Authorization": "Bearer correct-secret"}

        # Should not raise
        await require_auth(request=request, settings=Settings(_env_file=None))

    @pytest.mark.asyncio
    async def test_wrong_bearer_token_raises_401(self, monkeypatch, tmp_path):
        """Wrong Bearer token raises HTTPException 401."""
        config_file = tmp_path / "channels.yaml"
        config_file.write_text("projects: {}\n")
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
        monkeypatch.setenv("ROUTING_CONFIG_PATH", str(config_file))
        monkeypatch.setenv("WEBHOOK_SECRET", "correct-secret")
        from bot.config import get_settings, Settings
        get_settings.cache_clear()

        from bot.auth import require_auth
        from fastapi import HTTPException
        request = MagicMock()
        request.headers = {"Authorization": "Bearer wrong-secret"}

        with pytest.raises(HTTPException) as exc_info:
            await require_auth(request=request, settings=Settings(_env_file=None))
        assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_missing_authorization_header_raises_401(self, monkeypatch, tmp_path):
        """Missing Authorization header raises HTTPException 401."""
        config_file = tmp_path / "channels.yaml"
        config_file.write_text("projects: {}\n")
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
        monkeypatch.setenv("ROUTING_CONFIG_PATH", str(config_file))
        monkeypatch.setenv("WEBHOOK_SECRET", "correct-secret")
        from bot.config import get_settings, Settings
        get_settings.cache_clear()

        from bot.auth import require_auth
        from fastapi import HTTPException
        request = MagicMock()
        request.headers = {}

        with pytest.raises(HTTPException) as exc_info:
            await require_auth(request=request, settings=Settings(_env_file=None))
        assert exc_info.value.status_code == 401

    def test_auth_uses_compare_digest(self):
        """auth.py source must use secrets.compare_digest, not == on secret strings."""
        import inspect
        import bot.auth as auth_module
        source = inspect.getsource(auth_module)
        assert "secrets.compare_digest" in source, "Must use secrets.compare_digest"
        # Must NOT use string equality on the secret
        assert "== settings.webhook_secret" not in source, \
            "Must not use == for secret comparison"


# ---------------------------------------------------------------------------
# TelegramSender tests
# ---------------------------------------------------------------------------

class TestTelegramSender:
    """Verify TelegramSender.send_message makes correct HTTP call."""

    @pytest.mark.asyncio
    async def test_send_message_posts_to_correct_url(self):
        """send_message POSTs to https://api.telegram.org/bot{token}/sendMessage."""
        from bot.telegram import TelegramSender

        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.json = MagicMock(return_value={"ok": True, "result": {"message_id": 1}})

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_response)

        sender = TelegramSender(bot_token="test-token-123", http_client=mock_client)
        result = await sender.send_message(chat_id="-100123456", text="Hello World")

        mock_client.post.assert_called_once()
        call_args = mock_client.post.call_args
        url = call_args[0][0] if call_args[0] else call_args.kwargs.get("url", call_args[0][0])
        assert "api.telegram.org" in url
        assert "bot" in url
        assert "sendMessage" in url
        assert "test-token-123" in url

    @pytest.mark.asyncio
    async def test_send_message_includes_chat_id_and_text(self):
        """send_message passes chat_id and text in the request body."""
        from bot.telegram import TelegramSender

        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.json = MagicMock(return_value={"ok": True, "result": {"message_id": 1}})

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_response)

        sender = TelegramSender(bot_token="test-token", http_client=mock_client)
        await sender.send_message(chat_id="-100999", text="Test message")

        call_kwargs = mock_client.post.call_args.kwargs
        # JSON body should contain chat_id and text
        json_body = call_kwargs.get("json", {})
        assert json_body.get("chat_id") == "-100999"
        assert json_body.get("text") == "Test message"

    @pytest.mark.asyncio
    async def test_send_message_returns_parsed_json(self):
        """send_message returns parsed dict from Telegram API response."""
        from bot.telegram import TelegramSender

        expected = {"ok": True, "result": {"message_id": 42}}
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.json = MagicMock(return_value=expected)

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_response)

        sender = TelegramSender(bot_token="test-token", http_client=mock_client)
        result = await sender.send_message(chat_id="-100999", text="Test")

        assert result == expected

    @pytest.mark.asyncio
    async def test_send_photo_url(self):
        """send_photo with URL passes photo and caption in JSON payload."""
        from bot.telegram import TelegramSender

        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.json = MagicMock(return_value={"ok": True, "result": {"message_id": 10}})

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_response)

        sender = TelegramSender(bot_token="test-token", http_client=mock_client)
        result = await sender.send_photo(
            chat_id="-100999",
            photo="https://example.com/image.png",
            caption="Release Banner",
        )

        assert result["ok"] is True
        call_args = mock_client.post.call_args
        assert "sendPhoto" in call_args[0][0]
        json_body = call_args.kwargs.get("json", {})
        assert json_body.get("chat_id") == "-100999"
        assert json_body.get("photo") == "https://example.com/image.png"
        assert json_body.get("caption") == "Release Banner"
        assert json_body.get("parse_mode") == "HTML"

    @pytest.mark.asyncio
    async def test_send_photo_file(self):
        """send_photo with file tuple posts multipart data and files."""
        from bot.telegram import TelegramSender

        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.json = MagicMock(return_value={"ok": True, "result": {"message_id": 11}})

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_response)

        sender = TelegramSender(bot_token="test-token", http_client=mock_client)
        result = await sender.send_photo(
            chat_id="-100999",
            photo=("banner.png", b"fake-png-bytes"),
            caption="Release Banner",
        )

        assert result["ok"] is True
        call_args = mock_client.post.call_args
        assert "sendPhoto" in call_args[0][0]
        data = call_args.kwargs.get("data", {})
        files = call_args.kwargs.get("files", {})
        assert data.get("chat_id") == "-100999"
        assert data.get("caption") == "Release Banner"
        assert files.get("photo") == ("banner.png", b"fake-png-bytes")

    @pytest.mark.asyncio
    async def test_send_document_url(self):
        """send_document with URL passes document and caption in JSON payload."""
        from bot.telegram import TelegramSender

        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.json = MagicMock(return_value={"ok": True, "result": {"message_id": 12}})

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_response)

        sender = TelegramSender(bot_token="test-token", http_client=mock_client)
        result = await sender.send_document(
            chat_id="-100999",
            document="https://example.com/release.tar.gz",
            caption="Release Archive",
        )

        assert result["ok"] is True
        call_args = mock_client.post.call_args
        assert "sendDocument" in call_args[0][0]
        json_body = call_args.kwargs.get("json", {})
        assert json_body.get("chat_id") == "-100999"
        assert json_body.get("document") == "https://example.com/release.tar.gz"
        assert json_body.get("caption") == "Release Archive"

    @pytest.mark.asyncio
    async def test_send_document_file(self):
        """send_document with file tuple posts multipart data and files."""
        from bot.telegram import TelegramSender

        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.json = MagicMock(return_value={"ok": True, "result": {"message_id": 13}})

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_response)

        sender = TelegramSender(bot_token="test-token", http_client=mock_client)
        result = await sender.send_document(
            chat_id="-100999",
            document=("archive.zip", b"fake-zip-bytes"),
            caption="Release Archive",
        )

        assert result["ok"] is True
        call_args = mock_client.post.call_args
        assert "sendDocument" in call_args[0][0]
        data = call_args.kwargs.get("data", {})
        files = call_args.kwargs.get("files", {})
        assert data.get("chat_id") == "-100999"
        assert data.get("caption") == "Release Archive"
        assert files.get("document") == ("archive.zip", b"fake-zip-bytes")

    def test_is_image_filename(self):
        """is_image_filename correctly identifies image extensions."""
        from bot.telegram import is_image_filename

        assert is_image_filename("banner.png") is True
        assert is_image_filename("banner.PNG") is True
        assert is_image_filename("photo.jpg") is True
        assert is_image_filename("photo.jpeg") is True
        assert is_image_filename("animation.gif") is True
        assert is_image_filename("graphic.webp") is True
        assert is_image_filename("https://example.com/image.png?v=1") is True
        assert is_image_filename("release.zip") is False
        assert is_image_filename("app.tar.gz") is False
        assert is_image_filename("binary.exe") is False

