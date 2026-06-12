"""Pytest fixtures for webhook integration tests."""
import os
import pytest
import httpx

# Patch env vars before importing the app
TEST_ENV = {
    "TELEGRAM_BOT_TOKEN": "test-token",
    "TELEGRAM_CHAT_ID": "-100123456789",
    "WEBHOOK_SECRET": "test-secret",
}


@pytest.fixture(autouse=False)
def patch_env(monkeypatch):
    """Patch environment variables for all tests that need them."""
    for key, value in TEST_ENV.items():
        monkeypatch.setenv(key, value)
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
