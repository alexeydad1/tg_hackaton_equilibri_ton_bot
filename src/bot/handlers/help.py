"""Help command handler"""
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from src.bot.i18n import t

router = Router()


async def handler(message: Message, user: dict = None) -> None:
    """Handle /help command"""
    if user is None:
        from src.bot.middleware.user import get_or_create_user
        user = await get_or_create_user(message.from_user.id)

    lang = user.get("language", "ru")
    help_text = t("help_text", lang)

    await message.answer(help_text, parse_mode="HTML")
