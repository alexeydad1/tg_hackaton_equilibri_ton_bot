"""Connect wallet handler"""
from logging import getLogger

from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery

from src.models import async_session_maker, User
from src.utils.validation import validate_ton_address

logger = getLogger(__name__)
router = Router()


class ConnectFlow(StatesGroup):
    waiting_for_wallet = State()


async def handler(message: Message, user: dict, state: FSMContext) -> None:
    """Handle /connect command"""
    # If user already has wallet, show current
    if user.get("wallet_address"):
        wallet = user["wallet_address"]
        await message.answer(
            f"🔗 <b>Кошелек уже подключен</b>\n\n"
            f"Адрес: <code>{wallet[:10]}...{wallet[-6:]}</code>\n\n"
            f"Чтобы изменить, введите новый адрес:",
            parse_mode="HTML"
        )
        return

    connect_text = """
🔗 <b>Подключение кошелька</b>

Чтобы анализировать твой портфель, мне нужен адрес твоего кошелька TON.

⚠️ <b>Важно:</b>
• Я никогда не прошу приватный ключ
• Все действия требуют подтверждения через TON Connect
• Я только читаю данные и предлагаю сделки

📝 <b>Введи адрес кошелька:</b>
Формат: UQ... или EQ... (48 символов)

Для справки используйте /help
    """.strip()

    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cmd_cancel_connect")]
    ])

    await message.answer(connect_text, parse_mode="HTML", reply_markup=keyboard)

    # Set state to wait for wallet address
    await state.set_state(ConnectFlow.waiting_for_wallet)
    logger.info(f"User {user['telegram_id']} requested to connect wallet")


async def wallet_address_handler(message: Message, user: dict, state: FSMContext) -> None:
    """Handle wallet address input when in waiting_for_wallet state"""
    text = message.text.strip()

    # Validate address format
    is_valid, error_msg = validate_ton_address(text)
    if not is_valid:
        await message.answer(
            f"❌ {error_msg}\n\n"
            f"Пожалуйста, введите корректный адрес кошелька TON.\n"
            f"Формат: UQ... или EQ... (48 символов)\n\n"
            f"Для отмены используйте /cancel",
            parse_mode="HTML"
        )
        return

    # Save wallet address to database
    try:
        from sqlalchemy import update

        async with async_session_maker() as session:
            await session.execute(
                update(User)
                .where(User.id == user["id"])
                .values(wallet_address=text)
            )
            await session.commit()
            logger.info(f"Updated wallet_address for user {user['id']}: {text[:10]}...{text[-6:]}")

        # Update user dict in memory (for this request)
        user["wallet_address"] = text

    except Exception as e:
        logger.error(f"Failed to save wallet address for user {user['id']}: {e}", exc_info=True)
        await message.answer(
            "❌ Ошибка при сохранении адреса. Попробуйте позже.",
            parse_mode="HTML"
        )
        await state.clear()
        return

    # Clear FSM state
    await state.clear()

    # Show success message
    await message.answer(
        f"✅ <b>Кошелек подключен!</b>\n\n"
        f"Адрес: <code>{text[:10]}...{text[-6:]}</code>\n\n"
        f"Теперь вы можете использовать:\n"
        f"• /analyze — анализ портфеля\n"
        f"• /status — текущий статус\n"
        f"• /risk — оценка рисков\n"
        f"• /rebalance — ребалансировка",
        parse_mode="HTML"
    )


async def cancel_handler(message: Message, state: FSMContext) -> None:
    """Cancel connect flow"""
    await state.clear()
    await message.answer(
        "❌ Подключение отменено.\n\n"
        "Используйте /connect чтобы начать заново.",
        parse_mode="HTML"
    )


async def connect_callback(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle connect button - trigger connect flow"""
    await callback.answer()

    # Get user data first
    from src.bot.middleware.user import get_or_create_user
    user_data = await get_or_create_user(callback.from_user.id)

    # Check if wallet already connected
    if user_data.get("wallet_address"):
        wallet = user_data["wallet_address"]
        await callback.message.edit_text(
            f"🔗 <b>Кошелек уже подключен</b>\n\n"
            f"Адрес: <code>{wallet[:10]}...{wallet[-6:]}</code>\n\n"
            f"Чтобы изменить, введите новый адрес:\n"
            f"Или используйте /connect для повторного подключения.",
            parse_mode="HTML"
        )
        return

    # Show connect message
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cmd_cancel_connect")]
    ])

    await callback.message.edit_text(
        "🔗 <b>Подключение кошелька</b>\n\n"
        "Чтобы анализировать твой портфель, мне нужен адрес твоего кошелька TON.\n\n"
        "⚠️ <b>Важно:</b>\n"
        "• Я никогда не прошу приватный ключ\n"
        "• Все действия требуют подтверждения через TON Connect\n"
        "• Я только читаю данные и предлагаю сделки\n\n"
        "📝 <b>Введи адрес кошелька:</b>\n"
        "Формат: UQ... или EQ... (48 символов)\n\n"
        "Для отмены используйте /cancel",
        parse_mode="HTML",
        reply_markup=keyboard
    )

    # Set state to wait for wallet address
    await state.set_state(ConnectFlow.waiting_for_wallet)
    logger.info(f"User {user_data['telegram_id']} requested to connect wallet via button")


async def cancel_connect_callback(callback: CallbackQuery, state: FSMContext) -> None:
    """Cancel connect from button"""
    await state.clear()
    await callback.answer("❌ Подключение отменено")
    await callback.message.edit_text(
        "❌ Подключение отменено.\n\n"
        "Используйте /connect чтобы начать заново.",
        parse_mode="HTML"
    )


# Register callback handlers
router.callback_query.register(connect_callback, F.data == "cmd_connect")
router.callback_query.register(cancel_connect_callback, F.data == "cmd_cancel_connect")
