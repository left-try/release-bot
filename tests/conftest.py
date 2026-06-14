"""Pytest fixtures for webhook integration tests."""
import os
import pathlib
import pytest
import httpx


def pytest_configure(config):
    """Override basetemp to a project-local directory.

    The default AppData/Temp/pytest-of-<user> path can become inaccessible
    on Windows due to permission issues from previous test runs.  Using a
    project-local directory (which is writable and tracked in .gitignore)
    avoids this problem reliably across all test invocations.
    """
    project_root = pathlib.Path(__file__).parent.parent
    basetemp = project_root / ".pytest_tmp"
    config.option.basetemp = str(basetemp)

# Base env vars (without ROUTING_CONFIG_PATH — that requires a real tmp file)
_BASE_ENV = {
    "TELEGRAM_BOT_TOKEN": "test-token",
    "WEBHOOK_SECRET": "test-secret",
}


@pytest.fixture
def routing_config_file(tmp_path):
    """Write a minimal valid channels.yaml to a temp file and return its path.

    Includes both 'myapp' (for routing tests) and 'my-app' (for legacy
    webhook integration tests that use project='my-app' in their payloads).
    """
    config_file = tmp_path / "channels.yaml"
    config_file.write_text(
        "projects:\n"
        "  myapp:\n"
        "    - \"-100123456789\"\n"
        "  my-app:\n"
        "    - \"-100123456789\"\n"
    )
    return str(config_file)


@pytest.fixture(autouse=False)
def patch_env(monkeypatch, routing_config_file):
    """Patch environment variables for all tests that need them."""
    for key, value in _BASE_ENV.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setenv("ROUTING_CONFIG_PATH", routing_config_file)
    # Clear lru_cache so patched env is picked up
    from bot.config import get_settings
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
async def client(patch_env):
    """Async HTTP test client for the FastAPI app."""
    from bot.main import create_app
    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac
