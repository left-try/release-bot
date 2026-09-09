"""Telegram Bot API client.

TelegramSender is the only module that calls the Telegram API.
It is constructed with a bot token and an injected httpx.AsyncClient,
making it fully testable without real network calls.
"""
import httpx


IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp"}


def is_image_filename(filename_or_url: str) -> bool:
    """Determine if a filename or URL path has an image extension."""
    import os
    from urllib.parse import urlparse

    path = urlparse(filename_or_url).path
    ext = os.path.splitext(path)[1].lower()
    return ext in IMAGE_EXTENSIONS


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

    async def send_photo(
        self,
        chat_id: str,
        photo: str | tuple[str, bytes],
        caption: str | None = None,
    ) -> dict:
        """Post a photo to a Telegram chat/channel with an optional caption.

        Args:
            chat_id: The target chat or channel ID.
            photo: A photo URL/file_id string, or a (filename, bytes) tuple.
            caption: Optional caption text (HTML parse mode, max 1024 chars).

        Returns:
            Parsed JSON dict returned by the Telegram Bot API.

        Raises:
            httpx.HTTPStatusError: If the Telegram API returns a non-2xx status.
        """
        url = f"https://api.telegram.org/bot{self.bot_token}/sendPhoto"
        if isinstance(photo, str):
            payload = {
                "chat_id": chat_id,
                "photo": photo,
                "parse_mode": "HTML",
            }
            if caption:
                payload["caption"] = caption
            response = await self._client.post(url, json=payload)
        else:
            data = {
                "chat_id": chat_id,
                "parse_mode": "HTML",
            }
            if caption:
                data["caption"] = caption
            response = await self._client.post(url, data=data, files={"photo": photo})
        response.raise_for_status()
        return response.json()

    async def send_document(
        self,
        chat_id: str,
        document: str | tuple[str, bytes],
        caption: str | None = None,
    ) -> dict:
        """Post a document/file to a Telegram chat/channel with an optional caption.

        Args:
            chat_id: The target chat or channel ID.
            document: A document URL/file_id string, or a (filename, bytes) tuple.
            caption: Optional caption text (HTML parse mode, max 1024 chars).

        Returns:
            Parsed JSON dict returned by the Telegram Bot API.

        Raises:
            httpx.HTTPStatusError: If the Telegram API returns a non-2xx status.
        """
        url = f"https://api.telegram.org/bot{self.bot_token}/sendDocument"
        if isinstance(document, str):
            payload = {
                "chat_id": chat_id,
                "document": document,
                "parse_mode": "HTML",
            }
            if caption:
                payload["caption"] = caption
            response = await self._client.post(url, json=payload)
        else:
            data = {
                "chat_id": chat_id,
                "parse_mode": "HTML",
            }
            if caption:
                data["caption"] = caption
            response = await self._client.post(url, data=data, files={"document": document})
        response.raise_for_status()
        return response.json()

