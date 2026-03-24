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
from src.bot.i18n import t

logger = getLogger(__name__)
router = Router()


class RebalanceFlow(StatesGroup):
    """Rebalancing flow states"""
    waiting_confirmation = State()


async def handler(message: Message, user: dict, state: FSMContext) -> None:
    """Handle /rebalance command - show rebalancing recommendation"""
    lang = user.get("language", "ru")

    if not user.get("wallet_address"):
        await message.answer(t("error_no_wallet", lang))
        return

    await message.answer(t("rebalance_analysis", lang))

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

        # Generate LLM explanation - PASS USER'S LANGUAGE!
        portfolio_context = {
            "total_value_usd": allocation.get("total_value_usd", 0),
            "tokens": allocation.get("tokens", {}),
        }

        explanation = await llm.generate_rebalance_recommendation(
            decision, portfolio_context, language=lang, user_id=user["id"]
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

            # Localized messages
            if lang == "ru":
                response = f"""⚖️ <b>Рекомендация: Ребалансировка</b>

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
                error_msg = "❌ Ошибка при ребалансировке. Попробуйте позже."
            else:
                swaps_text = chr(10).join(swap_list) if swap_list else 'No swaps'
                response = f"""⚖️ <b>Recommendation: Rebalancing</b>

💰 <b>Portfolio value:</b> ${total_value}
📊 <b>Max drift:</b> {max_drift}% (threshold: {decision.get('threshold', 15)}%)

💬 <b>Reasoning:</b>
{explanation}

<b>Proposed swaps:</b>
{swaps_text}

💸 <b>Est. fees:</b> ${estimated_fees}

⚠️ <b>Risks:</b>
• Slippage on DEX (up to 1-3%)
• Price slippage on large volume
• Price change during transaction

✅ <b>To confirm:</b> /approve
❌ <b>To cancel:</b> /cancel

💡 <b>"Why?" question:</b> /why
                """.strip()
                error_msg = "❌ Rebalancing error. Please try again later."

            # Save plan to state for approval
            await state.update_data(rebalance_plan=plan)
            await state.set_state(RebalanceFlow.waiting_confirmation)

        else:
            if lang == "ru":
                response = f"""✅ <b>Ребалансировка не требуется</b>

💰 <b>Стоимость портфеля:</b> ${total_value}
📊 <b>Текущее отклонение:</b> {max_drift}% (в пределах нормы)

💬 <b>Обоснование:</b>
{explanation}

ℹ️ Ваш портфель сбалансирован. Следующая проверка через час.
                """.strip()
            else:
                response = f"""✅ <b>No rebalancing needed</b>

💰 <b>Portfolio value:</b> ${total_value}
📊 <b>Current drift:</b> {max_drift}% (within normal range)

💬 <b>Reasoning:</b>
{explanation}

ℹ️ Your portfolio is balanced. Next check in an hour.
                """.strip()

        await message.answer(response, parse_mode="HTML")

    except Exception as e:
        logger.error(f"Rebalance error for user {user["telegram_id"]}: {e}", exc_info=True)
        error_msg = "❌ Ошибка при ребалансировке. Попробуйте позже." if lang == "ru" else "❌ Rebalancing error. Please try again later."
        await message.answer(error_msg)


async def approve_handler(message: Message, user: dict, state: FSMContext) -> None:
    """Handle /approve - confirm rebalancing"""
    from src.bot.middleware.user import get_or_create_user
    user_data = await get_or_create_user(message.from_user.id)
    lang = user_data.get("language", "ru")

    if await state.get_state() != RebalanceFlow.waiting_confirmation:
        no_active = "❌ Нет активной ребалансировки для подтверждения." if lang == "ru" else "❌ No active rebalancing to confirm."
        await message.answer(no_active)
        return

    data = await state.get_data()
    plan = data.get("rebalance_plan")

    if not plan:
        not_found = "❌ План ребалансировки не найден." if lang == "ru" else "❌ Rebalancing plan not found."
        await message.answer(not_found)
        await state.clear()
        return

    approved = "✅ План ребалансировки принят!" if lang == "ru" else "✅ Rebalancing plan accepted!"
    await message.answer(approved)

    # NOTE: Auto-swaps via DEX integration coming in future version
    # Current version provides recommendations for manual execution
    swaps = plan.get("swaps", [])

    if swaps:
        swap_list = []
        for swap in swaps:
            if lang == "ru":
                swap_list.append(
                    f"💰 Продать {swap.get('amount_usd', 0):.2f} {swap.get('from_token')} → купить {swap.get('to_token')}"
                )
            else:
                swap_list.append(
                    f"💰 Sell {swap.get('amount_usd', 0):.2f} {swap.get('from_token')} → buy {swap.get('to_token')}"
                )

        if lang == "ru":
            rec_msg = (
                f"📋 <b>Рекомендации:</b>\n" + "\n".join(swap_list) +
                "\n\nℹ️ <b>Важно:</b> Текущая версия предоставляет рекомендации. "
                "Автоматическое исполнение свопов через DEX запланировано в следующей версии."
            )
        else:
            rec_msg = (
                f"📋 <b>Recommendations:</b>\n" + "\n".join(swap_list) +
                "\n\nℹ️ <b>Important:</b> Current version provides recommendations. "
                "Automatic DEX swap execution planned for next version."
            )

        await message.answer(rec_msg, parse_mode="HTML")
    else:
        no_swaps = "ℹ️ Нет свопов для исполнения." if lang == "ru" else "ℹ️ No swaps to execute."
        await message.answer(no_swaps)

    await state.clear()


async def cancel_handler(message: Message, state: FSMContext) -> None:
    """Handle /cancel - cancel rebalancing"""
    from src.bot.middleware.user import get_or_create_user
    user_data = await get_or_create_user(message.from_user.id)
    lang = user_data.get("language", "ru")

    if await state.get_state() != RebalanceFlow.waiting_confirmation:
        no_active = "❌ Нет активной операции для отмены." if lang == "ru" else "❌ No active operation to cancel."
        await message.answer(no_active)
        return

    cancelled = "❌ Ребалансировка отменена." if lang == "ru" else "❌ Rebalancing cancelled."
    await message.answer(cancelled)
    await state.clear()


async def why_handler(message: Message, user: dict, state: FSMContext) -> None:
    """Handle /why - explain rebalancing decision"""
    lang = user.get("language", "ru")

    if await state.get_state() != RebalanceFlow.waiting_confirmation:
        no_active = "❌ Нет активной ребалансировки." if lang == "ru" else "❌ No active rebalancing."
        await message.answer(no_active)
        return

    if lang == "ru":
        why_text = (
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
            "• Отклонение от инвестиционной стратегии"
        )
    else:
        why_text = (
            "💡 <b>Why rebalance?</b>\n\n"
            "Rebalancing returns portfolio to target allocation, "
            "managing risk and protecting against volatility.\n\n"
            "<b>Benefits:</b>\n"
            "• Maintains desired risk level\n"
            "• Locks in gains from appreciated assets\n"
            "• Buys undervalued assets\n"
            "• Automates investment strategy\n\n"
            "<b>Risks without rebalancing:</b>\n"
            "• Portfolio becomes too risky\n"
            "• Missed profit on undervalued assets\n"
            "• Deviation from investment strategy"
        )

    await message.answer(why_text, parse_mode="HTML")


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
