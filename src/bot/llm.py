"""LLM integration service for generating release notes from commits.

Calls OpenAI or any OpenAI-compatible chat completions endpoint (Ollama, vLLM,
Groq, DeepSeek, etc.) to summarize commit logs into user-friendly release notes.
If the API call fails, times out, or API key is not configured, it gracefully
falls back to a structured commit list.
"""
import logging
from typing import Any

import httpx

from bot.formatter import format_commits_fallback

logger = logging.getLogger(__name__)

DEFAULT_SYSTEM_PROMPT = (
    "You write concise, user-friendly release notes from git commits. "
    "Return plain text bullet points only, matching the language of the commits. "
    "Do not include markdown headers or hype."
)

DEFAULT_USER_PROMPT_TEMPLATE = (
    "Write short release notes based on these commits:\n\n{commits}"
)


class LLMService:
    """Async service to generate release notes via an OpenAI-compatible API."""

    def __init__(
        self,
        api_key: str | None = None,
        default_model: str = "gpt-4.1-nano",
        base_url: str = "https://api.openai.com/v1",
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self.api_key = api_key
        self.default_model = default_model
        self.base_url = base_url.rstrip("/")
        self._http_client = http_client

    def _format_commits_input(self, commits: str | list[str]) -> str:
        if isinstance(commits, list):
            return "\n".join(f"- {c.strip()}" for c in commits if c and c.strip())
        return commits.strip()

    def build_prompt(
        self,
        commits_text: str,
        custom_prompt: str | None = None,
    ) -> str:
        """Construct user prompt by interpolating or appending commits."""
        if not custom_prompt:
            return DEFAULT_USER_PROMPT_TEMPLATE.format(commits=commits_text)

        if "{commits}" in custom_prompt:
            return custom_prompt.format(commits=commits_text)

        return f"{custom_prompt.strip()}\n\nCommits:\n{commits_text}"

    async def generate_release_notes(
        self,
        commits: str | list[str],
        prompt: str | None = None,
        system_prompt: str | None = None,
        model: str | None = None,
    ) -> str:
        """Generate release notes from commits, or return fallback on failure.

        Args:
            commits: String or list of commit messages.
            prompt: Optional per-project prompt template or instructions.
            system_prompt: Optional per-project system instructions.
            model: Optional per-project model override.

        Returns:
            Generated release notes string, or raw formatted commit bullets on fallback.
        """
        fallback = format_commits_fallback(commits)

        if not self.api_key:
            logger.info("No LLM API key configured — using commit list fallback")
            return fallback

        commits_text = self._format_commits_input(commits)
        if not commits_text:
            return fallback

        user_content = self.build_prompt(commits_text, custom_prompt=prompt)
        system_content = system_prompt or DEFAULT_SYSTEM_PROMPT
        target_model = model or self.default_model

        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload: dict[str, Any] = {
            "model": target_model,
            "max_tokens": 500,
            "temperature": 0.4,
            "messages": [
                {"role": "system", "content": system_content},
                {"role": "user", "content": user_content},
            ],
        }

        try:
            if self._http_client is not None:
                response = await self._http_client.post(
                    url, headers=headers, json=payload, timeout=30.0
                )
            else:
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        url, headers=headers, json=payload, timeout=30.0
                    )

            if response.status_code == 200:
                data = response.json()
                choices = data.get("choices", [])
                if choices:
                    content = choices[0].get("message", {}).get("content", "")
                    if content and content.strip():
                        return content.strip()

            logger.warning(
                "LLM API returned status %s: %s — falling back to commit list",
                response.status_code,
                response.text,
            )
            return fallback
        except Exception as exc:  # noqa: BLE001
            logger.warning("LLM generation failed: %s — falling back to commit list", exc)
            return fallback
