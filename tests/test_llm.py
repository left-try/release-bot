"""Unit tests for LLMService (bot.llm)."""
import httpx
import pytest
from unittest.mock import AsyncMock, patch

from bot.llm import LLMService


@pytest.mark.asyncio
async def test_llm_without_api_key_returns_fallback():
    """LLMService without an API key returns formatted raw commits fallback."""
    service = LLMService(api_key=None)
    result = await service.generate_release_notes("fix: something\nfeat: another thing")
    assert "- fix: something" in result
    assert "- feat: another thing" in result


@pytest.mark.asyncio
async def test_llm_success_response():
    """LLMService parses and returns LLM response when HTTP 200 is returned."""
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_response = httpx.Response(
        200,
        json={
            "choices": [
                {
                    "message": {
                        "content": "• Added new messaging features\n• Fixed minor bugs",
                    }
                }
            ]
        },
        request=httpx.Request("POST", "https://api.openai.com/v1/chat/completions"),
    )
    mock_client.post.return_value = mock_response

    service = LLMService(api_key="test-key", http_client=mock_client)
    result = await service.generate_release_notes("- fix: something")

    assert result == "• Added new messaging features\n• Fixed minor bugs"
    mock_client.post.assert_called_once()
    call_kwargs = mock_client.post.call_args.kwargs
    assert call_kwargs["headers"]["Authorization"] == "Bearer test-key"
    assert call_kwargs["json"]["model"] == "gpt-4.1-nano"


@pytest.mark.asyncio
async def test_llm_custom_prompt_with_placeholder():
    """LLMService interpolates {commits} if present in custom prompt."""
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_response = httpx.Response(
        200,
        json={"choices": [{"message": {"content": "Custom summary"}}]},
        request=httpx.Request("POST", "https://api.openai.com/v1/chat/completions"),
    )
    mock_client.post.return_value = mock_response

    service = LLMService(api_key="test-key", http_client=mock_client)
    await service.generate_release_notes(
        commits="commit A\ncommit B",
        prompt="Audience: families.\nHere are commits:\n{commits}",
        system_prompt="Custom system",
        model="gpt-4o",
    )

    call_kwargs = mock_client.post.call_args.kwargs
    assert call_kwargs["json"]["model"] == "gpt-4o"
    messages = call_kwargs["json"]["messages"]
    assert messages[0]["content"] == "Custom system"
    assert "Audience: families.\nHere are commits:\ncommit A\ncommit B" in messages[1]["content"]


@pytest.mark.asyncio
async def test_llm_api_error_returns_fallback():
    """LLMService returns fallback without raising if the LLM API returns non-200."""
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_response = httpx.Response(
        500,
        text="Internal Server Error",
        request=httpx.Request("POST", "https://api.openai.com/v1/chat/completions"),
    )
    mock_client.post.return_value = mock_response

    service = LLMService(api_key="test-key", http_client=mock_client)
    result = await service.generate_release_notes("fix: crash on launch")

    assert "- fix: crash on launch" in result


@pytest.mark.asyncio
async def test_llm_network_exception_returns_fallback():
    """LLMService returns fallback without raising if network request fails."""
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.post.side_effect = httpx.ConnectTimeout("Timeout connecting to OpenAI")

    service = LLMService(api_key="test-key", http_client=mock_client)
    result = await service.generate_release_notes("fix: crash on launch")

    assert "- fix: crash on launch" in result
