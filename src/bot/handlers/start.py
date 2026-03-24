"""Start command handler - onboarding flow"""
from logging import getLogger

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery

from src.models import User, RiskProfile
from src.bot.handlers.help import handler as help_handler
from src.bot.handlers import connect, analyze, risk, status, rebalance
from src.bot.i18n import t

logger = getLogger(__name__)
router = Router()


async def handler(message: Message, user: dict = None) -> None:
    """Handle /start command - begin onboarding"""
    if user is None:
        from src.bot.middleware.user import get_or_create_user
        user = await get_or_create_user(message.from_user.id)

    user_name = message.from_user.first_name
    lang = user.get("language", "ru")

    welcome_text = t("welcome", lang, name=user_name)

    await message.answer(welcome_text, parse_mode="HTML")

    # Show risk profile selection keyboard
    from src.bot.keyboards.start import get_risk_profile_keyboard

    keyboard = get_risk_profile_keyboard(lang)

    # Get risk profile descriptions with percentages
    risk_texts = {
        "CONSERVATIVE": "🛡️ <b>Консервативный</b> — 40% TON, 60% стейблкоинов (минимальный риск)\n" if lang == "ru"
                      else "🛡️ <b>Conservative</b> — 40% TON, 60% stablecoins (minimal risk)\n",
        "BALANCED": "⚖️ <b>Балансированный</b> — 50% TON, 50% стейблкоинов (средний риск)\n" if lang == "ru"
                   else "⚖️ <b>Balanced</b> — 50% TON, 50% stablecoins (moderate risk)\n",
        "AGGRESSIVE": "🚀 <b>Агрессивный</b> — 70% TON, 30% стейблкоинов (высокий риск, высокий доход)" if lang == "ru"
                     else "🚀 <b>Aggressive</b> — 70% TON, 30% stablecoins (high risk, high return)",
    }

    await message.answer(
        t("select_risk_profile", lang) + "\n\n" + "\n".join(risk_texts.values()),
        parse_mode="HTML"
    )
    await message.answer(
        "Нажми кнопку ниже:" if lang == "ru" else "Press button below:",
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
        await callback.answer("❌ Неверный выбор" if False else "❌ Invalid choice")
        return

    # Update user risk profile
    from src.models import async_session_maker, User
    from sqlalchemy import select, update
    from src.bot.middleware.user import get_or_create_user

    wallet_address = None
    lang = "ru"  # default
    try:
        async with async_session_maker() as session:
            result = await session.execute(
                select(User).where(User.telegram_id == telegram_id)
            )
            user_obj = result.scalar_one_or_none()

            if not user_obj:
                # Create user if doesn't exist
                user_obj = User(
                    telegram_id=telegram_id,
                    risk_profile=selected_profile,
                    target_allocation={"TON": 0.5, "USDT": 0.5},
                )
                session.add(user_obj)
            else:
                user_obj.risk_profile = selected_profile
                # Set target allocation based on risk profile
                allocation_map = {
                    RiskProfile.CONSERVATIVE: {"TON": 0.40, "USDT": 0.60},
                    RiskProfile.BALANCED: {"TON": 0.50, "USDT": 0.50},
                    RiskProfile.AGGRESSIVE: {"TON": 0.70, "USDT": 0.30},
                }
                user_obj.target_allocation = allocation_map[selected_profile]

            await session.commit()

            # Get wallet address and language for later check
            wallet_address = user_obj.wallet_address
            lang = user_obj.language

        logger.info(f"User {telegram_id} selected risk profile: {selected_profile.value}")
    except Exception as e:
        logger.error(f"Error updating user {telegram_id}: {e}", exc_info=True)
        await callback.answer("❌ Ошибка сохранения" if lang == "ru" else "❌ Save error")
        return

    # Profile name translations
    profile_names = {
        RiskProfile.CONSERVATIVE: t("risk_conservative", lang),
        RiskProfile.BALANCED: t("risk_balanced", lang),
        RiskProfile.AGGRESSIVE: t("risk_aggressive", lang),
    }

    await callback.answer(f"✅ {profile_names[selected_profile]}")

    # Target allocation text
    allocation_map = {
        RiskProfile.CONSERVATIVE: {"TON": 0.40, "USDT": 0.60},
        RiskProfile.BALANCED: {"TON": 0.50, "USDT": 0.50},
        RiskProfile.AGGRESSIVE: {"TON": 0.70, "USDT": 0.30},
    }

    allocation_text = ", ".join([f"{k}: {int(v*100)}%" for k, v in allocation_map[selected_profile].items()])

    # Button labels
    btn_analyze = t("cmd_analyze", lang)
    btn_rebalance = t("cmd_rebalance", lang)
    btn_risk = t("cmd_risk", lang)
    btn_status = t("cmd_status", lang)
    btn_connect = t("button_connect", lang)

    # Check if wallet already connected
    if wallet_address:
        try:
            from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text=btn_analyze, callback_data="cmd_analyze")],
                [InlineKeyboardButton(text=btn_rebalance, callback_data="cmd_rebalance")],
                [InlineKeyboardButton(text=btn_risk, callback_data="cmd_risk")],
                [InlineKeyboardButton(text=btn_status, callback_data="cmd_status")],
            ])

            await callback.message.edit_text(
                f"{profile_names[selected_profile]}\n\n"
                f"📊 <b>Целевое распределение:</b>\n" if lang == "ru" else f"📊 <b>Target allocation:</b>\n"
                f"{allocation_text}\n\n"
                f"✅ Профиль настроен!\n" if lang == "ru" else f"✅ Profile configured!\n"
                f"✅ Кошелек уже подключен: <code>{wallet_address[:10]}...{wallet_address[-6:]}</code>\n\n" if lang == "ru" else f"✅ Wallet already connected: <code>{wallet_address[:10]}...{wallet_address[-6:]}</code>\n\n"
                f"<b>Выберите действие:</b>" if lang == "ru" else f"<b>Select action:</b>",
                parse_mode="HTML",
                reply_markup=keyboard
            )
        except Exception as e:
            logger.error(f"Error editing message: {e}", exc_info=True)
    else:
        try:
            from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text=btn_connect, callback_data="cmd_connect")]
            ])

            await callback.message.edit_text(
                f"{profile_names[selected_profile]}\n\n"
                f"📊 <b>Целевое распределение:</b>\n" if lang == "ru" else f"📊 <b>Target allocation:</b>\n"
                f"{allocation_text}\n\n"
                f"✅ Профиль настроен!\n\n" if lang == "ru" else f"✅ Profile configured!\n\n"
                f"🔗 <b>Следующий шаг:</b> подключите кошелёк" if lang == "ru" else f"🔗 <b>Next step:</b> connect wallet",
                parse_mode="HTML",
                reply_markup=keyboard
            )
        except Exception as e:
            logger.error(f"Error editing message: {e}", exc_info=True)


# Register callback handlers
router.callback_query.register(risk_profile_callback, F.data.startswith("risk_"))


# Menu command callbacks (after risk profile selection)
async def menu_command_callback(callback: CallbackQuery) -> None:
    """Handle menu command buttons"""
    command = callback.data.replace("cmd_", "")

    logger.info(f"Menu command callback: {command} from user {callback.from_user.id}")

    # analyze, risk, status - process here (no FSM state needed)
    await callback.answer()

    # Get user data (create if doesn't exist)
    from src.models import async_session_maker, User
    from sqlalchemy import select
    from src.bot.middleware.user import get_or_create_user

    async with async_session_maker() as session:
        result = await session.execute(
            select(User).where(User.telegram_id == callback.from_user.id)
        )
        user_obj = result.scalar_one_or_none()

    # Get user data (create if doesn't exist)
    user_data = await get_or_create_user(callback.from_user.id)

    # Import handlers
    if command == "analyze":
        from src.bot.handlers import analyze
        await analyze.handler(callback.message, user_data)
    elif command == "risk":
        from src.bot.handlers import risk as risk_handler
        await risk_handler.handler(callback.message, user_data)
    elif command == "status":
        from src.bot.handlers import status
        await status.handler(callback.message, user_data)
    else:
        await callback.message.answer("❌ Команда не найдена")

    await callback.answer()


router.callback_query.register(menu_command_callback, F.data.startswith("cmd_"))


async def first_message_handler(message: Message, user: dict) -> None:
    """Handle first message from user (no /start command)"""
    # Check if user just joined
    if message.text and not message.text.startswith("/"):
        # This is a regular text message, might be user's first message
        user_name = message.from_user.first_name
        lang = user.get("language", "ru")

        if lang == "ru":
            welcome_text = f"""
👋 Привет, {user_name}!

Добро пожаловать в <b>EquilibriTON</b> — AI-помощник для управления крипто-портфелем на TON.

🤖 <b>Что я умею:</b>
• 📊 Анализировать портфель
• ⚖️ Советовать когда ребалансировать
• ⚠️ Оценивать риски
• 💬 Отвечать на вопросы

Нажми <b>/start</b> чтобы начать!
            """.strip()
            btn_text = "🚀 Начать"
        else:
            welcome_text = f"""
👋 Hello {user_name}!

Welcome to <b>EquilibriTON</b> — AI assistant for managing crypto portfolio on TON blockchain.

🤖 <b>What I can do:</b>
• 📊 Analyze portfolio
• ⚖️ Advise when to rebalance
• ⚠️ Assess risks
• 💬 Answer questions

Press <b>/start</b> to get started!
            """.strip()
            btn_text = "🚀 Get Started"

        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=btn_text, callback_data="cmd_start_begin")]
        ])

        await message.answer(welcome_text, parse_mode="HTML", reply_markup=keyboard)


async def start_begin_callback(callback: CallbackQuery) -> None:
    """Handle "Начать" button - call /start handler"""
    await callback.answer()
    # Create fake message object
    from aiogram.types import Message
    fake_message = Message(message_id=callback.message.message_id)
    fake_message.from_user = callback.from_user
    fake_message.chat = callback.message.chat
    await handler(fake_message)


router.callback_query.register(start_begin_callback, F.data == "cmd_start_begin")
