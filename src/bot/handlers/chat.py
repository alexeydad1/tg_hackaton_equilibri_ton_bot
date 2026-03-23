"""Chat interface for natural language Q&A"""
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
    """Handle /chat command - enable chat mode"""
    await message.answer(
        "💬 <b>Режим чата активирован!</b>\n\n"
        "Задавайте вопросы о портфеле, рисках, ребалансировке.\n\n"
        "<b>Примеры:</b>\n"
        "• \"Почему продать TON?\"\n"
        "• \"Какие риски у портфеля?\"\n"
        "• \"Когда ребалансировать?\"\n\n"
        "Для выхода используйте /exit или кнопку ниже 👇",
        parse_mode="HTML"
    )

    # Note: In a real implementation, you'd set chat mode in user state
    # and handle all messages as chat when in that mode.
    # For MVP, we'll use a simple message handler.


async def message_handler(message: Message, user: dict) -> None:
    """Handle text messages when in chat mode"""
    text = message.text
    if not text or text.startswith("/"):
        return  # Not a chat message

    await message.answer("💭 Думаю...")

    try:
        # Get services
        llm = get_llm_service()

        # Build context from user data
        context = {
            "risk_profile": user["risk_profile"],
            "target_allocation": user["target_allocation"],
        }

        # Add portfolio data if wallet connected
        if user.get("wallet_address"):
            try:
                tonapi = await get_tonapi()
                analytics = PortfolioAnalytics(tonapi)

                portfolio_data = await tonapi.get_portfolio(user.get("wallet_address"), user_id=user["id"])
                if portfolio_data:
                    allocation = await analytics.calculate_portfolio_allocation(portfolio_data)

                    context["total_value_usd"] = allocation.get("total_value_usd", 0)

                    # Calculate drift
                    current_pct = {}
                    for symbol, data in allocation.get("tokens", {}).items():
                        current_pct[symbol] = data.get("percentage", 0)

                    target_pct = {k: v * 100 for k, v in user["target_allocation"].items()}
                    drift = await analytics.calculate_drift(current_pct, target_pct)

                    context["max_drift"] = drift.get("max_drift", 0)

            except Exception as e:
                logger.debug(f"Could not load portfolio context for user {user["telegram_id"]}: {e}")

        # Generate response with LLM
        response = await llm.chat(text, context, language="ru", history=None, user_id=user["id"])

        # Split long responses (Telegram limit is 4096 chars)
        if len(response) > 4000:
            chunks = [response[i:i+4000] for i in range(0, len(response), 4000)]
            for chunk in chunks:
                await message.answer(chunk)
        else:
            from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🚪 Выйти из чата", callback_data="cmd_exit_chat")]
            ])
            await message.answer(response, reply_markup=keyboard)

    except Exception as e:
        logger.error(f"Chat error for user {user["telegram_id"]}: {e}", exc_info=True)
        await message.answer(
            "❌ Ошибка при обработке сообщения. Попробуйте переформулировать вопрос."
        )


async def exit_handler(message: Message) -> None:
    """Handle /exit - exit chat mode"""
    await message.answer(
        "👋 Режим чата отключён.\n\n"
        "Используйте команды для взаимодействия с ботом:\n"
        "/analyze — анализ портфеля\n"
        "/rebalance — ребалансировка\n"
        "/status — статус портфеля\n"
        "/risk — оценка рисков"
    )


async def exit_chat_callback(callback: CallbackQuery) -> None:
    """Exit chat from button"""
    await callback.answer("👋 Выход из чата")
    await callback.message.edit_text(
        "👋 Режим чата отключён.\n\n"
        "Используйте команды для взаимодействия с ботом:\n"
        "/analyze — анализ портфеля\n"
        "/rebalance — ребалансировка\n"
        "/status — статус портфеля\n"
        "/risk — оценка рисков",
        parse_mode="HTML"
    )


# Register callback handler
router.callback_query.register(exit_chat_callback, F.data == "cmd_exit_chat")
