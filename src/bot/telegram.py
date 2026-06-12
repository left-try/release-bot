"""Telegram Bot API client.

TelegramSender is the only module that calls the Telegram API.
It is constructed with a bot token and an injected httpx.AsyncClient,
making it fully testable without real network calls.
"""
import httpx


class TelegramSender:
    """Sends messages to Telegram via the Bot API.

    Args:
        bot_token: The Telegram Bot API token from @BotFather.
        http_client: An httpx.AsyncClient instance (caller-owned lifecycle).
    """

    def __init__(self, bot_token: str, http_client: httpx.AsyncClient) -> None:
        self.bot_token = bot_token
        self._client = http_client

    async def send_message(self, chat_id: str, text: str) -> dict:
        """Post a text message to a Telegram chat/channel.

        Args:
            chat_id: The target chat or channel ID.
            text: The message text (HTML parse mode).

        Returns:
            Parsed JSON dict returned by the Telegram Bot API.

        Raises:
            httpx.HTTPStatusError: If the Telegram API returns a non-2xx status.
        """
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        response = await self._client.post(
            url,
            json={
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "HTML",
            },
        )
        response.raise_for_status()
        return response.json()
