"""Portfolio analysis command handlers"""
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message

from src.models import User
from src.services.analytics import PortfolioAnalytics
from src.services.llm import get_llm_service
from src.services.ton_api import get_tonapi

router = Router()


async def handler(message: Message, user: User) -> None:
    """Handle /analyze command - show portfolio analysis"""
    if not user.wallet_address:
        await message.answer(
            "❌ Сначала подключите кошелек:\n/connect"
        )
        return

    await message.answer("🔍 Анализирую портфель...")

    try:
        # Get services
        tonapi = await get_tonapi()
        analytics = PortfolioAnalytics(tonapi)
        llm = get_llm_service()

        # Fetch portfolio
        portfolio_data = await tonapi.get_portfolio(user.wallet_address)

        if not portfolio_data:
            await message.answer("❌ Портфель пуст или не удалось получить данные.")
            return

        # Calculate allocation
        allocation = await analytics.calculate_portfolio_allocation(portfolio_data)

        # Assess risk
        risk_assessment = analytics.assess_risk_level(
            allocation, user.risk_profile.value
        )

        # Generate explanation with LLM
        explanation = await llm.generate_portfolio_explanation(
            allocation, risk_assessment, language="ru"
        )

        # Format response
        tokens_list = []
        for symbol, data in allocation.get("tokens", {}).items():
            tokens_list.append(
                f"  <b>{symbol}</b>: {data.get('balance', 0):.4f} "
                f"(${data.get('value_usd', 0):.2f} = {data.get('percentage', 0)}%)"
            )

        response = f"""
📊 <b>Анализ портфеля</b>

💰 <b>Общая стоимость:</b> ${allocation.get('total_value_usd', 0)}

<b>Состав:</b>
{chr(10).join(tokens_list)}

⚠️ <b>Риск:</b> {risk_assessment.get('level', 'UNKNOWN')}
📈 <b>Оценка риска:</b> {risk_assessment.get('score', 0)}/100
{'✅' if risk_assessment.get('matches_profile') else '⚠️'} <b>Профиль:</b> {user.risk_profile.value}

💬 <b>Анализ AI:</b>
{explanation}
        """.strip()

        await message.answer(response, parse_mode="HTML")

    except Exception as e:
        await message.answer(f"❌ Ошибка при анализе: {e}")
        print(f"Analysis error: {e}")
