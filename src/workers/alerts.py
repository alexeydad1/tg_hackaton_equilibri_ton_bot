"""Alert queue and sender"""
import asyncio
import logging
from dataclasses import dataclass
from typing import Callable

from aiogram import Bot

from src.config import settings

logger = logging.getLogger(__name__)


@dataclass
class Alert:
    """Alert data"""
    telegram_id: int
    alert_type: str
    message: str
    timestamp: float


class AlertQueue:
    """Queue for sending alerts asynchronously"""

    def __init__(self) -> None:
        self.queue: asyncio.Queue[Alert] = asyncio.Queue()
        self.worker_task: asyncio.Task | None = None
        self.bot: Bot | None = None

    def set_bot(self, bot: Bot) -> None:
        """Set bot instance for sending messages"""
        self.bot = bot

    async def add_alert(
        self,
        telegram_id: int,
        alert_type: str,
        message: str,
    ) -> None:
        """Add alert to queue"""
        import time

        alert = Alert(
            telegram_id=telegram_id,
            alert_type=alert_type,
            message=message,
            timestamp=time.time(),
        )

        await self.queue.put(alert)
        logger.info(f"Alert queued: {alert_type} for {telegram_id}")

    async def start_worker(self) -> None:
        """Start background worker for sending alerts"""
        if self.worker_task and not self.worker_task.done():
            logger.warning("Alert worker already running")
            return

        self.worker_task = asyncio.create_task(self._worker())
        logger.info("Alert worker started")

    async def stop_worker(self) -> None:
        """Stop alert worker"""
        if self.worker_task:
            self.worker_task.cancel()
            try:
                await self.worker_task
            except asyncio.CancelledError:
                pass
            logger.info("Alert worker stopped")

    async def _worker(self) -> None:
        """Background worker to process alerts"""
        while True:
            try:
                alert = await self.queue.get()

                if not self.bot:
                    logger.error("Bot not set for alert sender")
                    continue

                try:
                    await self.bot.send_message(
                        chat_id=alert.telegram_id,
                        text=f"🔔 <b>Аллерт!</b>\n\n{alert.message}",
                        parse_mode="HTML",
                    )
                    logger.info(f"Alert sent to {alert.telegram_id}")

                except Exception as e:
                    logger.error(f"Error sending alert to {alert.telegram_id}: {e}")

                self.queue.task_done()

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in alert worker: {e}")


# Global alert queue instance
_alert_queue: AlertQueue | None = None


def get_alert_queue() -> AlertQueue:
    """Get or create alert queue"""
    global _alert_queue

    if _alert_queue is None:
        _alert_queue = AlertQueue()

    return _alert_queue
