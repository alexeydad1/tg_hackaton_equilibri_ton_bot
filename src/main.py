"""Application entry point"""
import asyncio
import logging
from signal import SIGINT, SIGTERM

from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode

from src.config import settings
from src.bot.router import router
from src.bot.middleware.user import UserMiddleware
from src.workers.monitor import get_monitor
from src.workers.alerts import get_alert_queue

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


async def main() -> None:
    """Main application entry point"""
    logger.info("Starting DeFi Rebalancer Bot")
    logger.info(f"Environment: {settings.environment}")

    # Initialize database
    from src.models import init_db, close_db

    await init_db()
    logger.info("Database initialized")

    # Initialize bot
    bot = Bot(token=settings.bot_token, parse_mode=ParseMode.HTML)
    dp = Dispatcher()

    # Register middleware
    dp.update.middleware(UserMiddleware())

    # Register router
    dp.include_router(router)

    # Initialize background monitoring
    monitor = get_monitor()
    alert_queue = get_alert_queue()
    alert_queue.set_bot(bot)

    # Start alert worker
    await alert_queue.start_worker()

    # Start portfolio monitoring
    await monitor.start()

    # Setup shutdown handlers
    def on_shutdown():
        logger.info("Shutting down...")
        asyncio.create_task(shutdown(bot, monitor, alert_queue))

    # Start polling with signal handlers
    logger.info("Bot started polling")
    try:
        await dp.start_polling(bot)
    finally:
        await shutdown(bot, monitor, alert_queue)
        logger.info("Bot stopped")


async def shutdown(bot: Bot, monitor, alert_queue) -> None:
    """Graceful shutdown"""
    logger.info("Running shutdown...")

    # Stop monitoring
    await monitor.stop()

    # Stop alert worker
    await alert_queue.stop_worker()

    # Close bot session
    await bot.session.close()

    # Close database
    from src.models import close_db

    await close_db()

    logger.info("Shutdown complete")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Application stopped")

