"""Statistics command handler"""
import httpx
from logging import getLogger

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from src.services.usage_tracker import UsageTracker
from src.services.ton_api import get_tonapi
from src.bot.i18n import t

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
    lang = user.get("language", "ru")

    loading_msg = "📊 Собираю статистику..." if lang == "ru" else "📊 Gathering statistics..."
    await message.answer(loading_msg)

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

        # Localized labels
        if lang == "ru":
            llm_title = "🤖 <b>LLM Usage (последние 7 дней)</b>"
            requests_label = "📊 Запросов:"
            tokens_label = "🔢 Токенов:"
            cost_label = "💰 Стоимость:"
            time_label = "⏱️ Сред. время:"
            by_type_label = "<b>По типам:</b>"
            req_word = "запросов"
            tokens_word = "токенов"
            ms_word = "мс"
            no_data = "Нет данных"
            tonapi_title = "🔗 <b>TonAPI Usage (последние 7 дней)</b>"
            success_label = "✅ Успешных:"
            by_endpoint_label = "<b>По endpoint:</b>"
            title = "📊 <b>Статистика использования</b>"
            note = "💡 <b>Примечание:</b> Стоимость LLM рассчитывается приблизительно."
            error_msg = "❌ Ошибка при получении статистики. Попробуйте позже."
        else:
            llm_title = "🤖 <b>LLM Usage (last 7 days)</b>"
            requests_label = "📊 Requests:"
            tokens_label = "🔢 Tokens:"
            cost_label = "💰 Cost:"
            time_label = "⏱️ Avg time:"
            by_type_label = "<b>By type:</b>"
            req_word = "requests"
            tokens_word = "tokens"
            ms_word = "ms"
            no_data = "No data"
            tonapi_title = "🔗 <b>TonAPI Usage (last 7 days)</b>"
            success_label = "✅ Success rate:"
            by_endpoint_label = "<b>By endpoint:</b>"
            title = "📊 <b>Usage Statistics</b>"
            note = "💡 <b>Note:</b> LLM cost is approximate."
            error_msg = "❌ Error fetching statistics. Please try again later."

        # Format LLM stats
        if "error" not in llm_stats:
            cost_usd = llm_stats.get('total_cost_usd', 0)
            cost_rub = cost_usd * rub_rate

            llm_section = f"""{llm_title}

{requests_label} {llm_stats.get('total_requests', 0)}
{tokens_label} {llm_stats.get('total_tokens', 0)}
{cost_label} {cost_rub:.2f} ₽ (${cost_usd:.4f})
{time_label} {llm_stats.get('avg_response_time_ms', 0)}{ms_word}

{by_type_label}
"""
            for req_type, data in llm_stats.get('by_type', {}).items():
                llm_section += f"• {req_type}: {data['count']} {req_word}, {data['tokens']} {tokens_word}\n"
        else:
            llm_section = f"\n🤖 <b>LLM Usage:</b> {no_data}\n"

        # Format TonAPI stats
        if "error" not in tonapi_stats:
            tonapi_section = f"""{tonapi_title}

{requests_label} {tonapi_stats.get('total_requests', 0)}
{success_label} {tonapi_stats.get('success_rate', 0)}%
{time_label} {tonapi_stats.get('avg_response_time_ms', 0)}{ms_word}

{by_endpoint_label}
"""
            for endpoint, data in tonapi_stats.get('by_endpoint', {}).items():
                tonapi_section += f"• {endpoint}: {data['count']} {req_word}, {data['avg_time']:.0f}{ms_word}\n"
        else:
            tonapi_section = f"\n🔗 <b>TonAPI Usage:</b> {no_data}\n"

        response = f"""{title}

{llm_section}

{tonapi_section}

{note}
        """.strip()

        await message.answer(response, parse_mode="HTML")

    except Exception as e:
        logger.error(f"Stats error for user {user.get('telegram_id')}: {e}", exc_info=True)
        await message.answer(error_msg)
