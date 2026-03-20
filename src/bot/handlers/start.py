"""Start command handler - onboarding flow"""
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from src.bot.handlers.help import handler as help_handler

router = Router()
start_router = Router()


async def handler(message: Message) -> None:
    """Handle /start command - begin onboarding"""
    user_id = message.from_user.id
    user_name = message.from_user.first_name

    welcome_text = f"""
👋 Привет, {user_name}!

Я — твой AI-помощник для управления крипто-портфелем на TON.

🔍 <b>Что я умею:</b>
• Анализировать твой портфель
• Советовать когда ребалансировать
• Объяснять решения на простом языке
• Выполнять свопы через DEX

🚀 <b>Давай начнём!</b>

Сначала выбери свой риск-профиль:
    """.strip()

    await message.answer(welcome_text, parse_mode="HTML")

    # Show risk profile selection keyboard
    from src.bot.keyboards.start import get_risk_profile_keyboard

    keyboard = get_risk_profile_keyboard()
    await message.answer(
        "Какой риск тебе подходит?",
        reply_markup=keyboard
    )
