"""Start command handler - onboarding flow"""
from logging import getLogger

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery

from src.models import User, RiskProfile
from src.bot.handlers.help import handler as help_handler

logger = getLogger(__name__)
router = Router()


async def handler(message: Message) -> None:
    """Handle /start command - begin onboarding"""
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


async def risk_profile_callback(callback: CallbackQuery) -> None:
    """Handle risk profile selection button press"""
    telegram_id = callback.from_user.id
    risk_choice = callback.data.replace("risk_", "")  # conservative, balanced, aggressive

    # Map string to RiskProfile enum
    risk_map = {
        "conservative": RiskProfile.CONSERVATIVE,
        "balanced": RiskProfile.BALANCED,
        "aggressive": RiskProfile.AGGRESSIVE,
    }

    selected_profile = risk_map.get(risk_choice)

    if not selected_profile:
        await callback.answer("❌ Неверный выбор")
        return

    # Update user risk profile
    from src.models import async_session_maker, User
    from sqlalchemy import select

    try:
        async with async_session_maker() as session:
            result = await session.execute(
                select(User).where(User.telegram_id == telegram_id)
            )
            user = result.scalar_one_or_none()

            if not user:
                # Create user if doesn't exist
                user = User(
                    telegram_id=telegram_id,
                    risk_profile=selected_profile,
                    target_allocation={"TON": 0.5, "USDT": 0.5},
                )
                session.add(user)
            else:
                user.risk_profile = selected_profile
                # Set target allocation based on risk profile
                allocation_map = {
                    RiskProfile.CONSERVATIVE: {"TON": 0.40, "USDT": 0.60},
                    RiskProfile.BALANCED: {"TON": 0.50, "USDT": 0.50},
                    RiskProfile.AGGRESSIVE: {"TON": 0.70, "USDT": 0.30},
                }
                user.target_allocation = allocation_map[selected_profile]

            await session.commit()

        logger.info(f"User {telegram_id} selected risk profile: {selected_profile.value}")
    except Exception as e:
        logger.error(f"Error updating user {telegram_id}: {e}", exc_info=True)
        await callback.answer("❌ Ошибка сохранения")
        return

    await callback.answer(f"✅ Выбран: {selected_profile.value}")

    # Send confirmation message
    profile_names = {
        RiskProfile.CONSERVATIVE: "🛡️ Консервативный",
        RiskProfile.BALANCED: "⚖️ Балансированный",
        RiskProfile.AGGRESSIVE: "🚀 Агрессивный",
    }

    allocation_map = {
        RiskProfile.CONSERVATIVE: {"TON": 0.40, "USDT": 0.60},
        RiskProfile.BALANCED: {"TON": 0.50, "USDT": 0.50},
        RiskProfile.AGGRESSIVE: {"TON": 0.70, "USDT": 0.30},
    }

    allocation_text = ", ".join([f"{k}: {int(v*100)}%" for k, v in allocation_map[selected_profile].items()])

    try:
        await callback.message.edit_text(
            f"{profile_names[selected_profile]}\n\n"
            f"📊 <b>Цевое распределение:</b>\n"
            f"{allocation_text}\n\n"
            f"✅ Профиль настроен!\n\n"
            f"🔗 <b>Следующий шаг:</b> подключите кошелек:\n"
            f"<code>/connect</code>",
            parse_mode="HTML"
        )
    except Exception as e:
        logger.error(f"Error editing message: {e}", exc_info=True)


# Register callback handlers
router.callback_query.register(risk_profile_callback, F.data.startswith("risk_"))
