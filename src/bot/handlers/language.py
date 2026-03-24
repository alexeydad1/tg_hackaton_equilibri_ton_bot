"""Language command handler - switch between RU and EN"""
from logging import getLogger

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardMarkup, InlineKeyboardButton

from src.models import async_session_maker, User
from src.bot.i18n import t
from sqlalchemy import update

logger = getLogger(__name__)
router = Router()


async def handler(message: Message, user: dict) -> None:
    """Handle /language command - show language selection"""
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

    current_lang = user.get("language", "ru")

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru"),
            InlineKeyboardButton(text="🇬🇧 English", callback_data="lang_en"),
        ],
    ])

    lang_display = {
        "ru": "🇷🇺 Русский",
        "en": "🇬🇧 English"
    }

    await message.answer(
        t("language_select", current_lang) +
        f"\n\n{t('stats_title', current_lang)}: {lang_display.get(current_lang, current_lang.upper())}",
        reply_markup=keyboard,
        parse_mode="HTML"
    )


async def language_callback(callback: CallbackQuery) -> None:
    """Handle language selection button press"""
    lang_code = callback.data.replace("lang_", "")  # "ru" or "en"

    if lang_code not in ("ru", "en"):
        await callback.answer("❌ Invalid language")
        return

    telegram_id = callback.from_user.id

    # Update user language in database
    try:
        async with async_session_maker() as session:
            await session.execute(
                update(User)
                .where(User.telegram_id == telegram_id)
                .values(language=lang_code)
            )
            await session.commit()
            logger.info(f"User {telegram_id} changed language to {lang_code}")

        await callback.answer(f"✅ {lang_code.upper()}")

        # Send confirmation message
        await callback.message.edit_text(
            t("language_selected", lang_code),
            parse_mode="HTML"
        )

    except Exception as e:
        logger.error(f"Error updating language for user {telegram_id}: {e}", exc_info=True)
        await callback.answer("❌ Error changing language")


# Register callback handler
router.callback_query.register(language_callback, F.data.startswith("lang_"))
