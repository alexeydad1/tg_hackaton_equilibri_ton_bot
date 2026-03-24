"""Chat interface for natural language Q&A"""
from logging import getLogger

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery

from src.models import User
from src.services.analytics import PortfolioAnalytics
from src.services.llm import get_llm_service
from src.services.ton_api import get_tonapi
from src.bot.i18n import t

logger = getLogger(__name__)
router = Router()


async def handler(message: Message, user: dict) -> None:
    """Handle /chat command - enable chat mode"""
    lang = user.get("language", "ru")

    if lang == "ru":
        chat_msg = (
            "💬 <b>Режим чата активирован!</b>\n\n"
            "Задавайте вопросы о портфеле, рисках, ребалансировке.\n\n"
            "<b>Примеры:</b>\n"
            "• \"Почему продать TON?\"\n"
            "• \"Какие риски у портфеля?\"\n"
            "• \"Когда ребалансировать?\"\n\n"
            "Для выхода используйте /exit или кнопку ниже 👇"
        )
        exit_btn = "🚪 Выйти из чата"
        thinking = "💭 Думаю..."
        error_msg = "❌ Ошибка при обработке сообщения. Попробуйте переформулировать вопрос."
    else:
        chat_msg = (
            "💬 <b>Chat mode activated!</b>\n\n"
            "Ask questions about portfolio, risks, rebalancing.\n\n"
            "<b>Examples:</b>\n"
            "• \"Why sell TON?\"\n"
            "• \"What are the portfolio risks?\"\n"
            "• \"When to rebalance?\"\n\n"
            "Use /exit or button below to exit 👇"
        )
        exit_btn = "🚪 Exit chat"
        thinking = "💭 Thinking..."
        error_msg = "❌ Error processing message. Try rephrasing your question."

    await message.answer(chat_msg, parse_mode="HTML")

    # Note: In a real implementation, you'd set chat mode in user state
    # and handle all messages as chat when in that mode.
    # For MVP, we'll use a simple message handler.


async def message_handler(message: Message, user: dict) -> None:
    """Handle text messages when in chat mode"""
    lang = user.get("language", "ru")
    text = message.text
    if not text or text.startswith("/"):
        return  # Not a chat message - ignore commands

    thinking = "💭 Думаю..." if lang == "ru" else "💭 Thinking..."
    exit_btn = "🚪 Выйти из чата" if lang == "ru" else "🚪 Exit chat"
    error_msg = "❌ Ошибка при обработке сообщения. Попробуйте переформулировать вопрос." if lang == "ru" else "❌ Error processing message. Try rephrasing your question."

    await message.answer(thinking)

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

        # Generate response with LLM - PASS USER'S LANGUAGE!
        response = await llm.chat(text, context, language=lang, history=None, user_id=user["id"])

        # Split long responses (Telegram limit is 4096 chars)
        if len(response) > 4000:
            chunks = [response[i:i+4000] for i in range(0, len(response), 4000)]
            for chunk in chunks:
                await message.answer(chunk)
        else:
            from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text=exit_btn, callback_data="cmd_exit_chat")]
            ])
            await message.answer(response, reply_markup=keyboard)

    except Exception as e:
        logger.error(f"Chat error for user {user["telegram_id"]}: {e}", exc_info=True)
        await message.answer(error_msg)


async def exit_handler(message: Message) -> None:
    """Handle /exit - exit chat mode"""
    # Get user language
    from src.bot.middleware.user import get_or_create_user
    user_data = await get_or_create_user(message.from_user.id)
    lang = user_data.get("language", "ru")

    if lang == "ru":
        exit_msg = (
            "👋 Режим чата отключён.\n\n"
            "Используйте команды для взаимодействия с ботом:\n"
            "/analyze — анализ портфеля\n"
            "/rebalance — ребалансировка\n"
            "/status — статус портфеля\n"
            "/risk — оценка рисков"
        )
        callback_answer = "👋 Выход из чата"
    else:
        exit_msg = (
            "👋 Chat mode disabled.\n\n"
            "Use commands to interact with the bot:\n"
            "/analyze — portfolio analysis\n"
            "/rebalance — rebalancing\n"
            "/status — portfolio status\n"
            "/risk — risk assessment"
        )
        callback_answer = "👋 Exit chat"

    await message.answer(exit_msg)


async def exit_chat_callback(callback: CallbackQuery) -> None:
    """Exit chat from button"""
    # Get user language
    from src.bot.middleware.user import get_or_create_user
    user_data = await get_or_create_user(callback.from_user.id)
    lang = user_data.get("language", "ru")

    callback_answer = "👋 Выход из чата" if lang == "ru" else "👋 Exit chat"
    await callback.answer(callback_answer)
    # Call exit handler directly with callback message
    await exit_handler(callback.message)


# Register callback handler
router.callback_query.register(exit_chat_callback, F.data == "cmd_exit_chat")
