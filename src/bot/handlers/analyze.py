"""Portfolio analysis command handlers"""
from logging import getLogger

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from src.services.analytics import PortfolioAnalytics
from src.services.llm import get_llm_service
from src.services.ton_api import get_tonapi

logger = getLogger(__name__)
router = Router()


async def handler(message: Message, user: dict) -> None:
    """Handle /analyze command - show portfolio analysis"""
    if not user.get("wallet_address"):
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
        logger.info(f"Fetching portfolio for user {user['id']}, wallet: {user['wallet_address'][:10]}...")
        portfolio_data = await tonapi.get_portfolio(user["wallet_address"], user_id=user["id"])
        logger.info(f"Portfolio data received: {len(portfolio_data)} jettons")

        # Also fetch native TON balance
        ton_balance = await tonapi.get_balance(user["wallet_address"])
        logger.info(f"Native TON balance: {ton_balance}")

        # Add TON to portfolio if balance > 0
        if ton_balance > 0:
            ton_price = await tonapi.get_token_price("TON")  # Get TON price
            logger.info(f"TON price: ${ton_price}")

            portfolio_data.append({
                "token_address": "TON",
                "symbol": "TON",
                "decimals": 9,
                "balance": ton_balance,
                "price_usd": ton_price,
                "image": "",  # TON has no jetton image
            })
            logger.info(f"Added TON to portfolio: {ton_balance} TON @ ${ton_price}")

        # Fetch prices for jettons that don't have prices yet
        for token in portfolio_data:
            if token["price_usd"] == 0 and token["symbol"] != "TON":
                token_address = token.get("token_address", "")
                if token_address and token_address != "TON":
                    price = await tonapi.get_token_price(token_address)
                    token["price_usd"] = price
                    logger.info(f"Fetched price for {token['symbol']}: ${price}")

        if not portfolio_data:
            logger.warning(f"Empty portfolio for user {user['id']} (no jettons, no TON balance)")
            await message.answer("❌ Портфель пуст или не удалось получить данные.")
            return

        # Calculate allocation
        allocation = await analytics.calculate_portfolio_allocation(portfolio_data)

        # Assess risk
        risk_assessment = analytics.assess_risk_level(
            allocation, user["risk_profile"]
        )

        # Generate explanation with LLM
        explanation = await llm.generate_portfolio_explanation(
            allocation, risk_assessment, language="ru", user_id=user["id"]
        )

        # Format response
        tokens_list = []
        for symbol, data in allocation.get("tokens", {}).items():
            tokens_list.append(
                f"  🪙 <b>{symbol}</b>: {data.get('balance', 0):.4f} "
                f"(${data.get('value_usd', 0):.2f} = {data.get('percentage', 0)}%)"
            )

        # Format risk profile for display
        risk_profile_display = user["risk_profile"]
        if hasattr(risk_profile_display, "value"):
            risk_profile_display = risk_profile_display.value
        elif isinstance(risk_profile_display, str) and risk_profile_display.startswith("RiskProfile."):
            risk_profile_display = risk_profile_display.split(".", 1)[1]

        response = f"""
📊 <b>Анализ портфеля</b>

💰 <b>Общая стоимость:</b> ${allocation.get('total_value_usd', 0)}

<b>Состав:</b>
{chr(10).join(tokens_list)}

⚠️ <b>Риск:</b> {risk_assessment.get('level', 'UNKNOWN')}
📈 <b>Оценка риска:</b> {risk_assessment.get('score', 0)}/100
{'✅' if risk_assessment.get('matches_profile') else '⚠️'} <b>Профиль:</b> {risk_profile_display.upper()}

💬 <b>Анализ AI:</b>
{explanation}
        """.strip()

        await message.answer(response, parse_mode="HTML")

    except Exception as e:
        logger.error(f"Analysis error for user {user["telegram_id"]}: {e}", exc_info=True)
        await message.answer("❌ Ошибка при анализе портфеля. Попробуйте позже.")
