"""In-process periodic alert scanner, started and stopped with the API lifespan."""

import asyncio
import contextlib
import logging

from services.alerts import AlertService

logger = logging.getLogger(__name__)


class AlertScheduler:
    def __init__(self, alerts: AlertService, interval_seconds: int) -> None:
        self._alerts = alerts
        self._interval = interval_seconds
        self._task: asyncio.Task[None] | None = None

    async def _loop(self) -> None:
        while True:
            try:
                await self._alerts.scan()
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("Scheduled alert scan failed")
            await asyncio.sleep(self._interval)

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._loop(), name="alert-scheduler")
            logger.info("Alert scheduler started (every %ss)", self._interval)

    async def stop(self) -> None:
        if self._task is not None:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
            self._task = None
