"""Integration tests for POST /webhook endpoint (Phase 1 regression suite, updated for fanout)."""
import pytest
import httpx
from unittest.mock import AsyncMock, patch, MagicMock

VALID_HEADERS = {
    "Authorization": "Bearer test-secret",
    "Content-Type": "application/json",
}
VALID_BODY = {"project": "my-app", "version": "1.2.3", "message": "Release notes"}


# ---------------------------------------------------------------------------
# Behavior 1: Valid token + valid body → 200
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_valid_request_returns_200(client):
    """POST /webhook with valid auth and body returns 200 {"ok": true, ...}."""
    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.return_value = (["-100123456789"], None)
        mock_instance = MockSender.return_value
        mock_instance.send_message = AsyncMock(
            return_value={"ok": True, "result": {"message_id": 1}}
        )
        response = await client.post("/webhook", headers=VALID_HEADERS, json=VALID_BODY)

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert "1/1" in body["detail"]


# ---------------------------------------------------------------------------
# Behavior 2: Missing Authorization header → 401
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_missing_auth_returns_401(client):
    """POST /webhook without Authorization header returns 401 {"ok": false, ...}."""
    headers = {"Content-Type": "application/json"}
    response = await client.post("/webhook", headers=headers, json=VALID_BODY)
    assert response.status_code == 401
    body = response.json()
    assert body["ok"] is False
    assert body["detail"] == "Unauthorized"


# ---------------------------------------------------------------------------
# Behavior 3: Wrong Bearer token → 401
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_wrong_token_returns_401(client):
    """POST /webhook with wrong Bearer token returns 401 {"ok": false, ...}."""
    headers = {
        "Authorization": "Bearer wrong-secret",
        "Content-Type": "application/json",
    }
    response = await client.post("/webhook", headers=headers, json=VALID_BODY)
    assert response.status_code == 401
    body = response.json()
    assert body["ok"] is False
    assert body["detail"] == "Unauthorized"


# ---------------------------------------------------------------------------
# Behavior 4: Valid token + Telegram API failure → 500
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_telegram_failure_returns_500(client):
    """POST /webhook with valid auth but all Telegram channels fail returns 500."""
    mock_http_response = MagicMock(spec=httpx.Response)
    mock_http_response.status_code = 400
    mock_http_response.request = MagicMock()

    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.return_value = (["-100123456789"], None)
        mock_instance = MockSender.return_value
        mock_instance.send_message = AsyncMock(
            side_effect=httpx.HTTPStatusError(
                "Bad Request", request=mock_http_response.request, response=mock_http_response
            )
        )
        response = await client.post("/webhook", headers=VALID_HEADERS, json=VALID_BODY)

    assert response.status_code == 500
    body = response.json()
    assert body["ok"] is False
    assert "detail" in body


# ---------------------------------------------------------------------------
# Behavior 5: Valid token + malformed body (missing required fields) → 422
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_malformed_body_returns_422(client):
    """POST /webhook with missing required body fields returns 422."""
    incomplete_body = {"project": "my-app"}  # missing version and message
    response = await client.post("/webhook", headers=VALID_HEADERS, json=incomplete_body)
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Behavior 6: GET /webhook → 405 Method Not Allowed
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_method_returns_405(client):
    """GET /webhook returns 405 Method Not Allowed."""
    response = await client.get("/webhook", headers=VALID_HEADERS)
    assert response.status_code == 405


# ---------------------------------------------------------------------------
# Guard: No real Telegram API calls
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_no_real_telegram_calls(client):
    """Ensure send_message is mocked and no real HTTP call to api.telegram.org is made."""
    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.return_value = (["-100123456789"], None)
        mock_instance = MockSender.return_value
        mock_instance.send_message = AsyncMock(
            return_value={"ok": True, "result": {"message_id": 1}}
        )
        response = await client.post("/webhook", headers=VALID_HEADERS, json=VALID_BODY)

    # The mock was called — not the real API
    mock_instance.send_message.assert_called_once()
    assert response.status_code == 200
