"""Connect wallet handler"""
from logging import getLogger

from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery

from src.models import async_session_maker, User
from src.utils.validation import validate_ton_address
from src.bot.i18n import t

logger = getLogger(__name__)
router = Router()


class ConnectFlow(StatesGroup):
    waiting_for_wallet = State()


async def handler(message: Message, user: dict, state: FSMContext) -> None:
    """Handle /connect command"""
    lang = user.get("language", "ru")

    # If user already has wallet, show current
    if user.get("wallet_address"):
        wallet = user["wallet_address"]
        if lang == "ru":
            msg = (
                f"🔗 <b>Кошелек уже подключен</b>\n\n"
                f"Адрес: <code>{wallet[:10]}...{wallet[-6:]}</code>\n\n"
                f"Чтобы изменить, введите новый адрес:"
            )
        else:
            msg = (
                f"🔗 <b>Wallet already connected</b>\n\n"
                f"Address: <code>{wallet[:10]}...{wallet[-6:]}</code>\n\n"
                f"To change, enter new address:"
            )
        await message.answer(msg, parse_mode="HTML")
        return

    # Get translated connect text
    connect_text = t("connect_instructions", lang)

    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

    cancel_btn = t("button_cancel_connect", lang)

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=cancel_btn, callback_data="cmd_cancel_connect")]
    ])

    await message.answer(connect_text, parse_mode="HTML", reply_markup=keyboard)

    # Set state to wait for wallet address
    await state.set_state(ConnectFlow.waiting_for_wallet)
    logger.info(f"User {user['telegram_id']} requested to connect wallet")


async def wallet_address_handler(message: Message, user: dict, state: FSMContext) -> None:
    """Handle wallet address input when in waiting_for_wallet state"""
    lang = user.get("language", "ru")
    text = message.text.strip()

    # Validate address format
    is_valid, error_msg = validate_ton_address(text)
    if not is_valid:
        if lang == "ru":
            msg = (
                f"❌ {error_msg}\n\n"
                f"Пожалуйста, введите корректный адрес кошелька TON.\n"
                f"Формат: UQ... или EQ... (48 символов)\n\n"
                f"Для отмены используйте /cancel"
            )
        else:
            msg = (
                f"❌ {error_msg}\n\n"
                f"Please enter a valid TON wallet address.\n"
                f"Format: UQ... or EQ... (48 characters)\n\n"
                f"Use /cancel to abort"
            )
        await message.answer(msg, parse_mode="HTML")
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
        error_msg = "❌ Ошибка при сохранении адреса. Попробуйте позже." if lang == "ru" else "❌ Error saving address. Please try again later."
        await message.answer(error_msg, parse_mode="HTML")
        await state.clear()
        return

    # Clear FSM state
    await state.clear()

    # Show success message
    success_msg = t("wallet_connected", lang, address=f"{text[:10]}...{text[-6:]}")
    await message.answer(success_msg, parse_mode="HTML")


async def cancel_handler(message: Message, state: FSMContext) -> None:
    """Cancel connect flow"""
    await state.clear()
    # Get user language
    from src.bot.middleware.user import get_or_create_user
    user_data = await get_or_create_user(message.from_user.id)
    lang = user_data.get("language", "ru")

    cancel_msg = t("connect_cancel", lang)
    await message.answer(cancel_msg, parse_mode="HTML")


async def connect_callback(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle connect button - trigger connect flow"""
    await callback.answer()

    # Get user data first
    from src.bot.middleware.user import get_or_create_user
    user_data = await get_or_create_user(callback.from_user.id)
    lang = user_data.get("language", "ru")

    # Check if wallet already connected
    if user_data.get("wallet_address"):
        wallet = user_data["wallet_address"]
        if lang == "ru":
            msg = (
                f"🔗 <b>Кошелек уже подключен</b>\n\n"
                f"Адрес: <code>{wallet[:10]}...{wallet[-6:]}</code>\n\n"
                f"Чтобы изменить, введите новый адрес:\n"
                f"Или используйте /connect для повторного подключения."
            )
        else:
            msg = (
                f"🔗 <b>Wallet already connected</b>\n\n"
                f"Address: <code>{wallet[:10]}...{wallet[-6:]}</code>\n\n"
                f"To change, enter new address:\n"
                f"Or use /connect to reconnect."
            )
        await callback.message.edit_text(msg, parse_mode="HTML")
        return

    # Show connect message
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

    cancel_btn = t("button_cancel_connect", lang)

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=cancel_btn, callback_data="cmd_cancel_connect")]
    ])

    connect_text = t("connect_instructions", lang)
    await callback.message.edit_text(
        connect_text,
        parse_mode="HTML",
        reply_markup=keyboard
    )

    # Set state to wait for wallet address
    await state.set_state(ConnectFlow.waiting_for_wallet)
    logger.info(f"User {user_data['telegram_id']} requested to connect wallet via button")


async def cancel_connect_callback(callback: CallbackQuery, state: FSMContext) -> None:
    """Cancel connect from button"""
    await state.clear()

    # Get user language
    from src.bot.middleware.user import get_or_create_user
    user_data = await get_or_create_user(callback.from_user.id)
    lang = user_data.get("language", "ru")

    cancel_text = t("connect_cancel", lang)
    await callback.answer("❌" if lang == "en" else "❌")
    await callback.message.edit_text(cancel_text, parse_mode="HTML")


# Register callback handlers
router.callback_query.register(connect_callback, F.data == "cmd_connect")
router.callback_query.register(cancel_connect_callback, F.data == "cmd_cancel_connect")
