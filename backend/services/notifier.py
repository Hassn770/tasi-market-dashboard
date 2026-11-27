"""Outbound alert notifications (Telegram Bot API), optional and failure-tolerant."""

import logging
from typing import Protocol

import httpx

logger = logging.getLogger(__name__)

TELEGRAM_API = "https://api.telegram.org"


class Notifier(Protocol):
    @property
    def enabled(self) -> bool: ...
    async def send(self, text: str) -> bool: ...


class NullNotifier:
    enabled = False

    async def send(self, text: str) -> bool:
        return False


class TelegramNotifier:
    def __init__(
        self, bot_token: str, chat_id: str, client: httpx.AsyncClient | None = None
    ) -> None:
        self._url = f"{TELEGRAM_API}/bot{bot_token}/sendMessage"
        self._chat_id = chat_id
        self._client = client or httpx.AsyncClient(timeout=10.0)
        self._owns_client = client is None

    @property
    def enabled(self) -> bool:
        return True

    async def send(self, text: str) -> bool:
        try:
            response = await self._client.post(
                self._url,
                json={"chat_id": self._chat_id, "text": text, "disable_web_page_preview": True},
            )
            response.raise_for_status()
            return True
        except httpx.HTTPError as exc:
            # Never log the URL: it contains the bot token.
            logger.warning("Telegram notification failed: %s", exc.__class__.__name__)
            return False

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()
