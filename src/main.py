"""Application entry point"""
import asyncio
import logging
import signal
from logging import getLogger

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand

from src.config import settings
from src.bot.router import router
from src.bot.middleware.user import UserMiddleware
from src.bot.middleware.ratelimit import RateLimitMiddleware
from src.workers.monitor import get_monitor
from src.workers.alerts import get_alert_queue
from src.services.ton_api import close_tonapi
from src.services.swap import close_dex_clients

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = getLogger(__name__)


async def set_bot_commands(bot: Bot) -> None:
    """Set bot commands menu"""
    commands = [
        BotCommand(command="start", description="🚀 Начать работу / Настроить профиль"),
        BotCommand(command="connect", description="🔗 Подключить кошелек"),
        BotCommand(command="analyze", description="📊 Анализ портфеля"),
        BotCommand(command="status", description="📈 Статус портфеля"),
        BotCommand(command="risk", description="⚠️ Оценка рисков"),
        BotCommand(command="rebalance", description="⚖️ Ребалансировка"),
        BotCommand(command="chat", description="💬 AI помощник"),
        BotCommand(command="stats", description="📉 Статистика"),
        BotCommand(command="language", description="🌐 Language / Язык"),
        BotCommand(command="help", description="❓ Помощь"),
    ]
    await bot.set_my_commands(commands)
    logger.info("Bot commands menu set")

    # Set bot description (shown in bot profile)
    description = """EquilibriTON — AI-помощник для управления крипто-портфелем на TON blockchain

Что я умею:
• Анализировать портфель в реальном времени
• Рассчитывать риски и drift от целевого распределения
• Рекомендовать когда ребалансировать
• Отвечать на вопросы о портфеле
• Отправлять алерты о критических отклонениях

Как начать:
Нажми /start чтобы выбрать риск-профиль и подключить кошелек

Основные команды:
/analyze — анализ портфеля
/rebalance — план ребалансировки
/chat — AI помощник
/stats — статистика""".strip()

    await bot.set_my_description(description)
    logger.info("Bot description set")

    # Set short description (shown in bot list)
    short_description = "AI-помощник для управления крипто-портфелем на TON. Анализ, риски, ребалансировка."
    await bot.set_my_short_description(short_description)
    logger.info("Bot short description set")


async def main() -> None:
    """Main application entry point"""
    logger.info("Starting DeFi Rebalancer Bot")
    logger.info(f"Environment: {settings.environment}")

    # Initialize database
    from src.models import init_db, close_db

    await init_db()
    logger.info("Database initialized")

    # Initialize bot
    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    await set_bot_commands(bot)
    dp = Dispatcher()

    # Register middleware (order matters - last registered runs first)
    dp.update.outer_middleware(RateLimitMiddleware(limit=10, window=60))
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

    # Setup signal handlers
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, lambda: asyncio.create_task(shutdown(bot, monitor, alert_queue, loop)))

    # Start polling
    logger.info("Bot started polling")
    try:
        await dp.start_polling(bot)
    finally:
        await shutdown(bot, monitor, alert_queue, loop)
        logger.info("Bot stopped")


async def shutdown(bot: Bot, monitor, alert_queue, loop) -> None:
    """Graceful shutdown"""
    logger.info("Running shutdown...")

    # Remove signal handlers
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.remove_signal_handler(sig)

    # Stop monitoring
    try:
        await monitor.stop()
    except Exception as e:
        logger.error(f"Error stopping monitor: {e}", exc_info=True)

    # Stop alert worker
    try:
        await alert_queue.stop_worker()
    except Exception as e:
        logger.error(f"Error stopping alert worker: {e}", exc_info=True)

    # Close API clients
    try:
        await close_tonapi()
    except Exception as e:
        logger.error(f"Error closing TonAPI client: {e}", exc_info=True)

    try:
        await close_dex_clients()
    except Exception as e:
        logger.error(f"Error closing DEX clients: {e}", exc_info=True)

    # Close bot session
    try:
        await bot.session.close()
    except Exception as e:
        logger.error(f"Error closing bot session: {e}", exc_info=True)

    # Close database
    from src.models import close_db

    try:
        await close_db()
    except Exception as e:
        logger.error(f"Error closing database: {e}", exc_info=True)

    logger.info("Shutdown complete")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Application stopped")

