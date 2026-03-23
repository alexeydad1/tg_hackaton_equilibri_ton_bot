"""Status command handler - show current portfolio drift"""
from decimal import Decimal
from logging import getLogger

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from src.models import User
from src.services.analytics import PortfolioAnalytics
from src.services.ton_api import get_tonapi

logger = getLogger(__name__)
router = Router()


async def handler(message: Message, user: dict) -> None:
    """Handle /status command - show drift from target allocation"""
    if not user.get("wallet_address"):
        await message.answer(
            "❌ Сначала подключите кошелек:\n/connect"
        )
        return

    await message.answer("📈 Проверяю статус...")

    try:
        # Get services
        tonapi = await get_tonapi()
        analytics = PortfolioAnalytics(tonapi)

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
            logger.info(f"Added TON to status: {ton_balance} TON @ ${ton_price}")

        # Calculate allocation
        allocation = await analytics.calculate_portfolio_allocation(portfolio_data)

        # Calculate current percentages
        current_pct = {}
        for symbol, data in allocation.get("tokens", {}).items():
            current_pct[symbol] = data.get("percentage", 0)

        # Calculate drift (convert to Decimal)
        target_pct = {k: Decimal(str(v)) * Decimal(100) for k, v in user["target_allocation"].items()}
        drift_analysis = await analytics.calculate_drift(current_pct, target_pct)

        # Format response
        tokens_status = []
        for token, drift_data in drift_analysis.get("tokens", {}).items():
            current = drift_data.get("current", 0)
            target = drift_data.get("target", 0)
            drift_val = drift_data.get("drift", 0)

            emoji = "✅" if abs(drift_val) < 5 else "⚠️" if abs(drift_val) < 15 else "🔴"
            direction = "↑" if drift_val > 0 else "↓" if drift_val < 0 else "→"

            tokens_status.append(
                f"  {emoji} <b>{token}</b>: {current}% (цель {target}%) {direction} {abs(drift_val):.1f}%"
            )

        max_drift = drift_analysis.get("max_drift", 0)
        needs_rebalance = drift_analysis.get("needs_rebalancing", False)
        threshold = drift_analysis.get("threshold", 15)

        status_emoji = "🔴" if needs_rebalance else "✅"
        status_text = "Требуется ребалансировка" if needs_rebalance else "В пределах нормы"

        response = f"""
📊 <b>Статус портфеля</b>

💰 <b>Стоимость:</b> ${allocation.get('total_value_usd', 0)}

<b>Отклонение от цели:</b>
{chr(10).join(tokens_status)}

{status_emoji} <b>Макс. отклонение:</b> {max_drift}% (порог: {threshold}%)
🎯 <b>Статус:</b> {status_text}

{f"⚠️ Рекомендую: /rebalance" if needs_rebalance else "✅ Портфель сбалансирован"}
        """.strip()

        await message.answer(response, parse_mode="HTML")

    except Exception as e:
        logger.error(f"Status error for user {user["telegram_id"]}: {e}", exc_info=True)
        await message.answer("❌ Ошибка при проверке статуса. Попробуйте позже.")
