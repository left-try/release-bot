"""Integration tests for ChannelRouter fanout in POST /webhook (Task 2 TDD)."""
import pytest
import httpx
from unittest.mock import AsyncMock, patch, MagicMock

VALID_HEADERS = {
    "Authorization": "Bearer test-secret",
    "Content-Type": "application/json",
}


# ---------------------------------------------------------------------------
# Behavior 1: Known project, all channels succeed → 200 with 2/2 detail
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_known_project_all_channels_succeed(client):
    """POST /webhook with known project (2 channels, both succeed) returns 200 ok=true, detail 2/2."""
    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.return_value = (["-100A", "-100B"], None)
        mock_sender_instance = MockSender.return_value
        mock_sender_instance.send_message = AsyncMock(
            return_value={"ok": True, "result": {"message_id": 1}}
        )
        response = await client.post(
            "/webhook",
            headers=VALID_HEADERS,
            json={"project": "myapp", "version": "1.0.0", "message": "Release notes"},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert "2/2" in body["detail"]
    assert len(body["results"]) == 2
    assert all(r["ok"] for r in body["results"])


# ---------------------------------------------------------------------------
# Behavior 2: Known project, partial failure (1 of 2 fails) → 200 with 1/2 detail
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_known_project_partial_failure(client):
    """POST /webhook with 2 channels where 1 fails returns 200 ok=true, detail 1/2."""
    mock_http_response = MagicMock(spec=httpx.Response)
    mock_http_response.status_code = 400
    mock_http_response.request = MagicMock()

    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.return_value = (["-100A", "-100B"], None)
        # First call succeeds, second raises HTTPStatusError
        mock_sender_instance = MockSender.return_value
        mock_sender_instance.send_message = AsyncMock(
            side_effect=[
                {"ok": True, "result": {"message_id": 1}},
                httpx.HTTPStatusError(
                    "Bad Request",
                    request=mock_http_response.request,
                    response=mock_http_response,
                ),
            ]
        )
        response = await client.post(
            "/webhook",
            headers=VALID_HEADERS,
            json={"project": "myapp", "version": "1.0.0", "message": "Release notes"},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert "1/2" in body["detail"]
    results = body["results"]
    assert len(results) == 2
    ok_results = [r for r in results if r["ok"]]
    fail_results = [r for r in results if not r["ok"]]
    assert len(ok_results) == 1
    assert len(fail_results) == 1
    assert "error" in fail_results[0]


# ---------------------------------------------------------------------------
# Behavior 3: Known project, total failure (both fail) → 500 with 0/2 detail
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_known_project_total_failure(client):
    """POST /webhook with 2 channels where both fail returns 500 ok=false, detail 0/2."""
    mock_http_response = MagicMock(spec=httpx.Response)
    mock_http_response.status_code = 400
    mock_http_response.request = MagicMock()

    with patch("bot.webhook.ChannelRouter") as MockRouter, \
         patch("bot.webhook.TelegramSender") as MockSender:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.return_value = (["-100A", "-100B"], None)
        mock_sender_instance = MockSender.return_value
        mock_sender_instance.send_message = AsyncMock(
            side_effect=httpx.HTTPStatusError(
                "Bad Request",
                request=mock_http_response.request,
                response=mock_http_response,
            )
        )
        response = await client.post(
            "/webhook",
            headers=VALID_HEADERS,
            json={"project": "myapp", "version": "1.0.0", "message": "Release notes"},
        )

    assert response.status_code == 500
    body = response.json()
    assert body["ok"] is False
    assert "0/2" in body["detail"]
    assert len(body["results"]) == 2
    assert all(not r["ok"] for r in body["results"])


# ---------------------------------------------------------------------------
# Behavior 4: Unknown project → 404 with ok=false and project name in detail
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_unknown_project_returns_404(client):
    """POST /webhook with unknown project returns 404 ok=false without leaking config (T-02-02)."""
    with patch("bot.webhook.ChannelRouter") as MockRouter:
        mock_router_instance = MockRouter.return_value
        mock_router_instance.resolve.side_effect = KeyError("Unknown project: 'ghost'")
        response = await client.post(
            "/webhook",
            headers=VALID_HEADERS,
            json={"project": "ghost", "version": "1.0.0", "message": "Should not send"},
        )

    assert response.status_code == 404
    body = response.json()
    assert body["ok"] is False
    assert "ghost" in body["detail"]
    # Security: response must not reveal channel IDs or other project names
    assert "-100" not in body["detail"]


# ---------------------------------------------------------------------------
# Behavior 5: Auth is still enforced (no routing mocks needed; auth runs first)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_auth_still_enforced(client):
    """POST /webhook without Authorization header still returns 401."""
    headers = {"Content-Type": "application/json"}
    response = await client.post(
        "/webhook",
        headers=headers,
        json={"project": "myapp", "version": "1.0.0", "message": "Release notes"},
    )
    assert response.status_code == 401
    body = response.json()
    assert body["ok"] is False
