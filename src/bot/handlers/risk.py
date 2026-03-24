"""Risk assessment command handler"""
from logging import getLogger

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery

from src.models import User
from src.services.analytics import PortfolioAnalytics
from src.services.llm import get_llm_service
from src.services.ton_api import get_tonapi

logger = getLogger(__name__)
router = Router()


async def handler(message: Message, user: dict) -> None:
    """Handle /risk command - show risk assessment"""
    if not user.get("wallet_address"):
        await message.answer(
            "❌ Сначала подключите кошелек:\n/connect"
        )
        return

    await message.answer("⚠️ Анализирую риски...")

    try:
        # Get services
        tonapi = await get_tonapi()
        analytics = PortfolioAnalytics(tonapi)
        llm = get_llm_service()

        # Fetch portfolio
        portfolio_data = await tonapi.get_portfolio(user.get("wallet_address"), user_id=user["id"])

        if not portfolio_data:
            await message.answer("❌ Портфель пуст или не удалось получить данные.")
            return

        # Add TON balance
        ton_balance = await tonapi.get_balance(user.get("wallet_address"))
        if ton_balance > 0:
            ton_price = await tonapi.get_token_price("TON")
            portfolio_data.append({
                "token_address": "TON",
                "symbol": "TON",
                "decimals": 9,
                "balance": ton_balance,
                "price_usd": ton_price,
                "image": "",
            })
            logger.info(f"Added TON to risk: {ton_balance} TON @ ${ton_price}")

        # Calculate allocation
        allocation = await analytics.calculate_portfolio_allocation(portfolio_data)

        # Assess risk
        risk_assessment = analytics.assess_risk_level(
            allocation, user["risk_profile"]
        )

        # Format response
        risk_level = risk_assessment.get("level", "UNKNOWN")
        risk_score = risk_assessment.get("score", 0)
        matches_profile = risk_assessment.get("matches_profile", False)
        recommendation = risk_assessment.get("recommendation", "")

        # Format risk profile for display
        risk_profile_display = user["risk_profile"]
        if hasattr(risk_profile_display, "value"):
            risk_profile_display = risk_profile_display.value
        elif isinstance(risk_profile_display, str) and risk_profile_display.startswith("RiskProfile."):
            risk_profile_display = risk_profile_display.split(".", 1)[1]

        # Risk emoji
        risk_emojis = {
            "LOW": "🟢",
            "MODERATE": "🟡",
            "HIGH": "🟠",
            "VERY_HIGH": "🔴",
            "UNKNOWN": "⚪",
        }

        response = f"""
⚠️ <b>Оценка рисков</b>

🎯 <b>Ваш профиль:</b> {risk_profile_display.upper()}
{risk_emojis.get(risk_level, "⚪")} <b>Текущий риск:</b> {risk_level}
📊 <b>Балл риска:</b> {risk_score}/100

{'✅' if matches_profile else '⚠️'} <b>Соответствие профилю:</b> {'Да' if matches_profile else 'Нет'}

💡 <b>Рекомендация:</b>
{recommendation}

💰 <b>Стоимость портфеля:</b> ${allocation.get('total_value_usd', 0)}
        """.strip()

        await message.answer(response, parse_mode="HTML")

    except Exception as e:
        logger.error(f"Risk assessment error for user {user["telegram_id"]}: {e}", exc_info=True)
        await message.answer("❌ Ошибка при оценке рисков. Попробуйте позже.")


async def risk_callback(callback: CallbackQuery) -> None:
    """Handle risk button - trigger risk assessment"""
    await callback.answer()

    # Get user data first
    from src.bot.middleware.user import get_or_create_user
    user_data = await get_or_create_user(callback.from_user.id)

    # Call the risk handler directly
    await handler(callback.message, user_data)


# Register callback handler
router.callback_query.register(risk_callback, F.data == "cmd_risk")
