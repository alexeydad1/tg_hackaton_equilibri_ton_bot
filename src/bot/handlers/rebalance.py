"""Rebalancing command handler with interactive flow"""
from logging import getLogger

from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery

from src.models import User
from src.services.analytics import PortfolioAnalytics
from src.services.rebalance import RebalanceService
from src.services.llm import get_llm_service
from src.services.ton_api import get_tonapi

logger = getLogger(__name__)
router = Router()


class RebalanceFlow(StatesGroup):
    """Rebalancing flow states"""
    waiting_confirmation = State()


async def handler(message: Message, user: dict, state: FSMContext) -> None:
    """Handle /rebalance command - show rebalancing recommendation"""
    if not user.get("wallet_address"):
        await message.answer(
            "❌ Сначала подключите кошелек:\n/connect"
        )
        return

    await message.answer("⚖️ Анализирую необходимость ребалансировки...")

    try:
        # Get services
        tonapi = await get_tonapi()
        analytics = PortfolioAnalytics(tonapi)
        rebalance_service = RebalanceService(analytics)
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
            logger.info(f"Added TON to rebalance: {ton_balance} TON @ ${ton_price}")

        # Calculate allocation
        allocation = await analytics.calculate_portfolio_allocation(portfolio_data)

        # Calculate current percentages
        current_pct = {}
        for symbol, data in allocation.get("tokens", {}).items():
            current_pct[symbol] = data.get("percentage", 0)

        # Make rebalancing decision
        decision = await rebalance_service.should_rebalance(
            user["target_allocation"], current_pct
        )

        should_rebalance = decision.get("should_rebalance", False)

        # Generate LLM explanation
        portfolio_context = {
            "total_value_usd": allocation.get("total_value_usd", 0),
            "tokens": allocation.get("tokens", {}),
        }

        explanation = await llm.generate_rebalance_recommendation(
            decision, portfolio_context, language="ru", user_id=user["id"]
        )

        # Format response
        total_value = allocation.get("total_value_usd", 0)
        max_drift = decision.get("max_drift", 0)

        if should_rebalance:
            # Generate rebalancing plan
            plan = await rebalance_service.generate_rebalance_plan(
                portfolio_data,
                user["target_allocation"],
                total_value,
            )

            swaps = plan.get("swaps", [])
            swap_list = []
            for swap in swaps[:5]:  # Limit to 5 swaps
                swap_list.append(
                    f"  💱 {swap.get('amount_usd', 0)} {swap.get('from_token', '?')} → {swap.get('to_token', '?')}"
                )

            estimated_fees = plan.get("estimated_fees", 0)

            response = f"""
⚖️ <b>Рекомендация: Ребалансировка</b>

💰 <b>Стоимость портфеля:</b> ${total_value}
📊 <b>Макс. отклонение:</b> {max_drift}% (порог: {decision.get('threshold', 15)}%)

💬 <b>Обоснование:</b>
{explanation}

<b>Предлагаемые свопы:</b>
{chr(10).join(swap_list) if swap_list else 'Нет свопов'}

💸 <b>Примерная комиссия:</b> ${estimated_fees}

⚠️ <b>Риски:</b>
• Сlip_loss на DEX (до 1-3%)
• Проскальзывание при большом объёме
• Изменение цены во время транзакции

✅ <b>Для подтверждения:</b> /approve
❌ <b>Для отмены:</b> /cancel

💡 <b>Вопрос "почему?"</b>: /why
            """.strip()

            # Save plan to state for approval
            await state.update_data(rebalance_plan=plan)
            await state.set_state(RebalanceFlow.waiting_confirmation)

        else:
            response = f"""
✅ <b>Ребалансировка не требуется</b>

💰 <b>Стоимость портфеля:</b> ${total_value}
📊 <b>Текущее отклонение:</b> {max_drift}% (в пределах нормы)

💬 <b>Обоснование:</b>
{explanation}

ℹ️ Ваш портфель сбалансирован. Следующая проверка через час.
            """.strip()

        await message.answer(response, parse_mode="HTML")

    except Exception as e:
        logger.error(f"Rebalance error for user {user["telegram_id"]}: {e}", exc_info=True)
        await message.answer("❌ Ошибка при ребалансировке. Попробуйте позже.")


async def approve_handler(message: Message, user: dict, state: FSMContext) -> None:
    """Handle /approve - confirm rebalancing"""
    if await state.get_state() != RebalanceFlow.waiting_confirmation:
        await message.answer("❌ Нет активной ребалансировки для подтверждения.")
        return

    data = await state.get_data()
    plan = data.get("rebalance_plan")

    if not plan:
        await message.answer("❌ План ребалансировки не найден.")
        await state.clear()
        return

    await message.answer("✅ План ребалансировки принят!")

    # NOTE: Auto-swaps via DEX integration coming in future version
    # Current version provides recommendations for manual execution
    swaps = plan.get("swaps", [])

    if swaps:
        swap_list = []
        for swap in swaps:
            swap_list.append(
                f"💰 Продать {swap.get('amount_usd', 0):.2f} {swap.get('from_token')} → купить {swap.get('to_token')}"
            )

        await message.answer(
            f"📋 <b>Рекомендации:</b>\n" + "\n".join(swap_list) +
            "\n\nℹ️ <b>Важно:</b> Текущая версия предоставляет рекомендации. "
            "Автоматическое исполнение свопов через DEX запланировано в следующей версии.",
            parse_mode="HTML"
        )
    else:
        await message.answer("ℹ️ Нет свопов для исполнения.")

    await state.clear()


async def cancel_handler(message: Message, state: FSMContext) -> None:
    """Handle /cancel - cancel rebalancing"""
    if await state.get_state() != RebalanceFlow.waiting_confirmation:
        await message.answer("❌ Нет активной операции для отмены.")
        return

    await message.answer("❌ Ребалансировка отменена.")
    await state.clear()


async def why_handler(message: Message, user: dict, state: FSMContext) -> None:
    """Handle /why - explain rebalancing decision"""
    if await state.get_state() != RebalanceFlow.waiting_confirmation:
        await message.answer("❌ Нет активной ребалансировки.")
        return

    await message.answer(
        "💡 <b>Почему ребалансировка?</b>\n\n"
        "Ребалансировка возвращает портфель к целевому распределению, "
        "управляя рисками и защищая от волатильности.\n\n"
        "<b>Преимущества:</b>\n"
        "• Поддерживает желаемый уровень риска\n"
        "• Фиксирует прибыли с выросших активов\n"
        "• Покупает недооцененные активы\n"
        "• Автоматизирует стратегию инвестирования\n\n"
        "<b>Риски без ребалансировки:</b>\n"
        "• Портфель становится слишком рискованным\n"
        "• Упущенная прибыль на недооцененных активах\n"
        "• Отклонение от инвестиционной стратегии",
        parse_mode="HTML"
    )


async def rebalance_callback(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle rebalance button - trigger rebalance flow"""
    await callback.answer()

    # Get user data first
    from src.bot.middleware.user import get_or_create_user
    user_data = await get_or_create_user(callback.from_user.id)

    # Call the rebalance handler directly
    await handler(callback.message, user_data, state)


# Register callback handler
router.callback_query.register(rebalance_callback, F.data == "cmd_rebalance")
