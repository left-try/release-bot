"""Unit tests for ChannelRouter (Task 1 TDD)."""
import os
import pytest

from pydantic import ValidationError


# ---------------------------------------------------------------------------
# ChannelRouter tests
# ---------------------------------------------------------------------------

class TestChannelRouter:
    """Verify ChannelRouter loads YAML config and resolves project names."""

    def test_load_valid_config(self, tmp_path):
        """ChannelRouter with valid YAML sets _routes and resolve returns correct list."""
        config_file = tmp_path / "channels.yaml"
        config_file.write_text(
            "projects:\n"
            "  myapp:\n"
            "    - \"-100123456789\"\n"
        )
        from bot.router import ChannelRouter
        router = ChannelRouter(str(config_file))
        result = router.resolve("myapp")
        assert result == ["-100123456789"]

    def test_resolve_known_project(self, tmp_path):
        """resolve returns list of all channel IDs for a multi-channel project."""
        config_file = tmp_path / "channels.yaml"
        config_file.write_text(
            "projects:\n"
            "  myapp:\n"
            "    - \"-100123\"\n"
            "    - \"-100456\"\n"
        )
        from bot.router import ChannelRouter
        router = ChannelRouter(str(config_file))
        result = router.resolve("myapp")
        assert result == ["-100123", "-100456"]

    def test_resolve_unknown_project_raises_key_error(self, tmp_path):
        """resolve('noexist') raises KeyError with the project name in the message."""
        config_file = tmp_path / "channels.yaml"
        config_file.write_text(
            "projects:\n"
            "  myapp:\n"
            "    - \"-100123\"\n"
        )
        from bot.router import ChannelRouter
        router = ChannelRouter(str(config_file))
        with pytest.raises(KeyError) as exc_info:
            router.resolve("noexist")
        assert "noexist" in str(exc_info.value)

    def test_missing_config_file_raises_file_not_found(self):
        """ChannelRouter('/nonexistent/path/channels.yaml') raises FileNotFoundError."""
        from bot.router import ChannelRouter
        with pytest.raises(FileNotFoundError):
            ChannelRouter("/nonexistent/path/channels.yaml")

    def test_uses_yaml_safe_load(self, tmp_path):
        """ChannelRouter uses yaml.safe_load (security requirement T-02-01)."""
        import inspect
        import bot.router as router_module
        source = inspect.getsource(router_module)
        assert "yaml.safe_load" in source, "Must use yaml.safe_load, not yaml.load"
        assert "yaml.load(" not in source, "Must NOT use yaml.load (unsafe)"


# ---------------------------------------------------------------------------
# Settings tests for routing_config_path
# ---------------------------------------------------------------------------

class TestSettingsRoutingConfigPath:
    """Verify Settings has routing_config_path, not telegram_chat_id."""

    def test_routing_config_path_required(self, monkeypatch):
        """Settings() without ROUTING_CONFIG_PATH raises ValidationError."""
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "some-token")
        monkeypatch.setenv("WEBHOOK_SECRET", "some-secret")
        monkeypatch.delenv("ROUTING_CONFIG_PATH", raising=False)
        from bot.config import get_settings, Settings
        get_settings.cache_clear()
        with pytest.raises(Exception):  # pydantic ValidationError
            Settings(_env_file=None)

    def test_routing_config_path_present(self, monkeypatch, tmp_path):
        """Settings() with ROUTING_CONFIG_PATH set returns the path as str."""
        config_file = tmp_path / "channels.yaml"
        config_file.write_text("projects: {}\n")
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "some-token")
        monkeypatch.setenv("WEBHOOK_SECRET", "some-secret")
        monkeypatch.setenv("ROUTING_CONFIG_PATH", str(config_file))
        from bot.config import get_settings, Settings
        get_settings.cache_clear()
        s = Settings(_env_file=None)
        assert s.routing_config_path == str(config_file)

    def test_no_telegram_chat_id_field(self, monkeypatch, tmp_path):
        """Settings no longer has a telegram_chat_id field (AttributeError if accessed)."""
        config_file = tmp_path / "channels.yaml"
        config_file.write_text("projects: {}\n")
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "some-token")
        monkeypatch.setenv("WEBHOOK_SECRET", "some-secret")
        monkeypatch.setenv("ROUTING_CONFIG_PATH", str(config_file))
        from bot.config import get_settings, Settings
        get_settings.cache_clear()
        s = Settings(_env_file=None)
        assert not hasattr(s, "telegram_chat_id"), \
            "telegram_chat_id must be removed from Settings"
