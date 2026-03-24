"""Statistics command handler"""
import httpx
from logging import getLogger

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from src.services.usage_tracker import UsageTracker
from src.services.ton_api import get_tonapi

logger = getLogger(__name__)
router = Router()


async def get_usd_to_rub_rate() -> float:
    """Get current USD to RUB exchange rate from Central Bank of Russia"""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            # CBR daily JSON API
            response = await client.get("https://www.cbr-xml-daily.ru/daily_json.js")
            response.raise_for_status()
            data = response.json()

            # Find USD exchange rate
            for currency in data:
                if currency["CharCode"] == "USD":
                    rate = float(currency["Value"] / currency["Nominal"])
                    logger.info(f"Current USD/RUB rate: {rate}")
                    return rate

            # Fallback if USD not found
            logger.warning("USD rate not found in CBR response, using fallback")
            return 92.5
    except Exception as e:
        logger.error(f"Error fetching USD/RUB rate: {e}, using fallback")
        return 92.5


async def handler(message: Message, user: dict) -> None:
    """Handle /stats command - show API usage statistics"""
    await message.answer("📊 Собираю статистику...")

    try:
        # Get current USD to RUB rate
        rub_rate = await get_usd_to_rub_rate()

        # Get LLM stats
        llm_stats = await UsageTracker.get_llm_stats(
            user_id=user.get("id"), days=7
        )

        # Get TonAPI stats
        tonapi_stats = await UsageTracker.get_tonapi_stats(
            user_id=user.get("id"), days=7
        )

        # Format LLM stats
        if "error" not in llm_stats:
            cost_usd = llm_stats.get('total_cost_usd', 0)
            cost_rub = cost_usd * rub_rate

            llm_section = f"""
🤖 <b>LLM Usage (последние 7 дней)</b>

📊 Запросов: {llm_stats.get('total_requests', 0)}
🔢 Токенов: {llm_stats.get('total_tokens', 0)}
💰 Стоимость: {cost_rub:.2f} ₽ (${cost_usd:.4f})
⏱️ Сред. время: {llm_stats.get('avg_response_time_ms', 0)}мс

<b>По типам:</b>
"""
            for req_type, data in llm_stats.get('by_type', {}).items():
                llm_section += f"• {req_type}: {data['count']} запросов, {data['tokens']} токенов\n"
        else:
            llm_section = "\n🤖 <b>LLM Usage:</b> Нет данных\n"

        # Format TonAPI stats
        if "error" not in tonapi_stats:
            tonapi_section = f"""
🔗 <b>TonAPI Usage (последние 7 дней)</b>

📊 Запросов: {tonapi_stats.get('total_requests', 0)}
✅ Успешных: {tonapi_stats.get('success_rate', 0)}%
⏱️ Сред. время: {tonapi_stats.get('avg_response_time_ms', 0)}мс

<b>По endpoint:</b>
"""
            for endpoint, data in tonapi_stats.get('by_endpoint', {}).items():
                tonapi_section += f"• {endpoint}: {data['count']} запросов, {data['avg_time']:.0f}мс\n"
        else:
            tonapi_section = "\n🔗 <b>TonAPI Usage:</b> Нет данных\n"

        response = f"""
📊 <b>Статистика использования</b>

{llm_section}

{tonapi_section}

💡 <b>Примечание:</b> Стоимость LLM рассчитывается приблизительно.
        """.strip()

        await message.answer(response, parse_mode="HTML")

    except Exception as e:
        logger.error(f"Stats error for user {user.get('telegram_id')}: {e}", exc_info=True)
        await message.answer("❌ Ошибка при получении статистики. Попробуйте позже.")
