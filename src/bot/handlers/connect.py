"""Connect wallet handler"""
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

router = Router()


async def handler(message: Message) -> None:
    """Handle /connect command"""
    connect_text = """
🔗 <b>Подключение кошелька</b>

Чтобы анализировать твой портфель, мне нужен адрес твоего кошелька TON.

⚠️ <b>Важно:</b>
• Я никогда не прошу приватный ключ
• Все действия требуют подтверждения через TON Connect
• Я только читаю данные и предлагаю сделки

📝 <b>Введи адрес кошелька:</b>
Формат: UQ... или EQ... (48 символов)

Или поделись через TON Connect (в разработке).
    """.strip()

    await message.answer(connect_text, parse_mode="HTML")
