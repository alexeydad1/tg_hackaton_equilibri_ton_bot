"""Connect wallet handler"""
from logging import getLogger

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from src.models import User
from src.utils.validation import validate_ton_address

logger = getLogger(__name__)
router = Router()


async def handler(message: Message, user: User) -> None:
    """Handle /connect command"""
    # If user already has wallet, show current
    if user.wallet_address:
        await message.answer(
            f"🔗 <b>Кошелек уже подключен</b>\n\n"
            f"Адрес: <code>{user.wallet_address[:10]}...{user.wallet_address[-6:]}</code>\n\n"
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

    await message.answer(connect_text, parse_mode="HTML")
