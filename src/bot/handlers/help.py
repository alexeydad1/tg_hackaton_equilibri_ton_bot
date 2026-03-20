"""Help command handler"""
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

router = Router()


async def handler(message: Message) -> None:
    """Handle /help command"""
    help_text = """
📖 <b>Команды бота:</b>

/start — Начать работу с ботом
/analyze — Анализ портфеля
/rebalance — Получить рекомендацию по ребалансировке
/status — Текущий статус портфеля
/chat — Задать вопрос
/connect — Подключить кошелек

🤖 <b>О боте:</b>
Я анализирую твой портфель на TON блокчейне и помогу управлять рисками.
Все решения объясняю на простом языке.

💬 <b>Примеры вопросов:</b>
• "Почему стоит продать TON?"
• "Какие риски у моего портфеля?"
• "Когда лучше ребалансировать?"
    """.strip()

    await message.answer(help_text, parse_mode="HTML")
