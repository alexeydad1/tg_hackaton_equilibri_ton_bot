"""Keyboards for onboarding flow"""
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def get_risk_profile_keyboard(lang: str = "ru") -> InlineKeyboardMarkup:
    """Get risk profile selection keyboard"""
    builder = InlineKeyboardBuilder()

    if lang == "ru":
        buttons = [
            "🛡️ Консервативный (40% TON / 60% USDT)",
            "⚖️ Балансированный (50% TON / 50% USDT)",
            "🚀 Агрессивный (70% TON / 30% USDT)",
        ]
    else:
        buttons = [
            "🛡️ Conservative (40% TON / 60% USDT)",
            "⚖️ Balanced (50% TON / 50% USDT)",
            "🚀 Aggressive (70% TON / 30% USDT)",
        ]

    builder.row(
        InlineKeyboardButton(
            text=buttons[0],
            callback_data="risk_conservative"
        ),
    )
    builder.row(
        InlineKeyboardButton(
            text=buttons[1],
            callback_data="risk_balanced"
        ),
    )
    builder.row(
        InlineKeyboardButton(
            text=buttons[2],
            callback_data="risk_aggressive"
        ),
    )

    return builder.as_markup()


def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Get main menu keyboard"""
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(text="📊 Анализ", callback_data="menu_analyze"),
        InlineKeyboardButton(text="⚖️ Ребалансировка", callback_data="menu_rebalance"),
    )
    builder.row(
        InlineKeyboardButton(text="📈 Статус", callback_data="menu_status"),
        InlineKeyboardButton(text="💬 Чат", callback_data="menu_chat"),
    )
    builder.row(
        InlineKeyboardButton(text="⚙️ Настройки", callback_data="menu_settings"),
    )

    return builder.as_markup()
