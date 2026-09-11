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
        """ChannelRouter with valid YAML (list-form) — resolve returns (channels, None) tuple."""
        config_file = tmp_path / "channels.yaml"
        config_file.write_text(
            "projects:\n"
            "  myapp:\n"
            "    - \"-100123456789\"\n"
        )
        from bot.router import ChannelRouter
        router = ChannelRouter(str(config_file))
        channels, template = router.resolve("myapp")
        assert channels == ["-100123456789"]
        assert template is None

    def test_resolve_known_project(self, tmp_path):
        """resolve returns (channels, None) for a multi-channel list-form project."""
        config_file = tmp_path / "channels.yaml"
        config_file.write_text(
            "projects:\n"
            "  myapp:\n"
            "    - \"-100123\"\n"
            "    - \"-100456\"\n"
        )
        from bot.router import ChannelRouter
        router = ChannelRouter(str(config_file))
        channels, template = router.resolve("myapp")
        assert channels == ["-100123", "-100456"]
        assert template is None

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

    def test_dict_form_with_template_returns_tuple(self, tmp_path):
        """resolve on dict-form project with template key returns (channels, template_str)."""
        config_file = tmp_path / "channels.yaml"
        config_file.write_text(
            "projects:\n"
            "  myapp:\n"
            "    channels:\n"
            "      - \"-100123\"\n"
            '    template: "{project} released v{version}"\n'
        )
        from bot.router import ChannelRouter
        router = ChannelRouter(str(config_file))
        channels, template = router.resolve("myapp")
        assert channels == ["-100123"]
        assert template == "{project} released v{version}"

    def test_dict_form_without_template_returns_none_template(self, tmp_path):
        """resolve on dict-form project without template key returns template=None."""
        config_file = tmp_path / "channels.yaml"
        config_file.write_text(
            "projects:\n"
            "  myapp:\n"
            "    channels:\n"
            "      - \"-100123\"\n"
        )
        from bot.router import ChannelRouter
        router = ChannelRouter(str(config_file))
        channels, template = router.resolve("myapp")
        assert channels == ["-100123"]
        assert template is None

    def test_mixed_projects_list_and_dict_form(self, tmp_path):
        """Config with mixed list-form and dict-form projects resolves each correctly."""
        config_file = tmp_path / "channels.yaml"
        config_file.write_text(
            "projects:\n"
            "  listapp:\n"
            "    - \"-100001\"\n"
            "  dictapp:\n"
            "    channels:\n"
            "      - \"-100002\"\n"
            '    template: "{project} v{version}"\n'
        )
        from bot.router import ChannelRouter
        router = ChannelRouter(str(config_file))
        list_channels, list_template = router.resolve("listapp")
        dict_channels, dict_template = router.resolve("dictapp")
        assert list_channels == ["-100001"]
        assert list_template is None
        assert dict_channels == ["-100002"]
        assert dict_template == "{project} v{version}"

    def test_invalid_project_entry_raises_value_error(self, tmp_path):
        """A project entry that is not a list or dict raises ValueError on init."""
        config_file = tmp_path / "channels.yaml"
        config_file.write_text(
            "projects:\n"
            "  badapp: 12345\n"
        )
        from bot.router import ChannelRouter
        with pytest.raises(ValueError) as exc_info:
            ChannelRouter(str(config_file))
        assert "badapp" in str(exc_info.value)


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


class TestChannelRouterLLMConfig:
    """Verify ChannelRouter parses optional llm configuration correctly."""

    def test_llm_config_parsed(self, tmp_path):
        """ChannelRouter correctly parses llm block in Form B."""
        config_file = tmp_path / "channels.yaml"
        config_file.write_text(
            "projects:\n"
            "  stovo:\n"
            "    channels:\n"
            "      - \"-100123\"\n"
            "    llm:\n"
            "      enabled: true\n"
            "      system: \"System prompt here\"\n"
            "      prompt: \"User prompt here\"\n"
            "      model: \"gpt-4o\"\n"
        )
        from bot.router import ChannelRouter
        router = ChannelRouter(str(config_file))
        route = router.get_route("stovo")
        assert route.channels == ["-100123"]
        assert route.template is None
        assert route.llm is not None
        assert route.llm.enabled is True
        assert route.llm.system == "System prompt here"
        assert route.llm.prompt == "User prompt here"
        assert route.llm.model == "gpt-4o"

        # resolve() remains 2-tuple backwards compatible
        channels, template = router.resolve("stovo")
        assert channels == ["-100123"]
        assert template is None

    def test_invalid_llm_type_raises_value_error(self, tmp_path):
        """Non-dict llm field raises ValueError."""
        config_file = tmp_path / "channels.yaml"
        config_file.write_text(
            "projects:\n"
            "  badapp:\n"
            "    channels:\n"
            "      - \"-100123\"\n"
            "    llm: \"invalid-not-a-dict\"\n"
        )
        from bot.router import ChannelRouter
        with pytest.raises(ValueError, match="'llm' must be a mapping"):
            ChannelRouter(str(config_file))
