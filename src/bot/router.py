"""Telegram bot router and handlers setup"""
from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.types import Message

from src.bot.handlers import (
    start, help, connect, analyze, status, risk, rebalance, chat, stats, language
)

# Create main router
router = Router()

# Register command handlers
router.message.register(start.handler, Command("start"))
router.message.register(help.handler, Command("help"))
router.message.register(connect.handler, Command("connect"))
router.message.register(analyze.handler, Command("analyze"))
router.message.register(status.handler, Command("status"))
router.message.register(risk.handler, Command("risk"))
router.message.register(rebalance.handler, Command("rebalance"))
router.message.register(rebalance.approve_handler, Command("approve"))
router.message.register(rebalance.cancel_handler, Command("cancel"))
router.message.register(rebalance.why_handler, Command("why"))
router.message.register(chat.handler, Command("chat"))
router.message.register(chat.exit_handler, Command("exit"))
router.message.register(stats.handler, Command("stats"))
router.message.register(language.handler, Command("language"))

# Register callback query handlers
# IMPORTANT: Register exact matches BEFORE general patterns
router.callback_query.register(start.start_begin_callback, F.data == "cmd_start_begin")
router.callback_query.register(connect.connect_callback, F.data == "cmd_connect")
router.callback_query.register(connect.cancel_connect_callback, F.data == "cmd_cancel_connect")
router.callback_query.register(rebalance.rebalance_callback, F.data == "cmd_rebalance")
router.callback_query.register(risk.risk_callback, F.data == "cmd_risk")
router.callback_query.register(chat.exit_chat_callback, F.data == "cmd_exit_chat")
router.callback_query.register(language.language_callback, F.data.startswith("lang_"))
router.callback_query.register(start.risk_profile_callback, F.data.startswith("risk_"))
router.callback_query.register(start.menu_command_callback, F.data.startswith("cmd_"))

# Register FSM state handlers (before general text handler)
router.message.register(connect.wallet_address_handler, StateFilter(connect.ConnectFlow.waiting_for_wallet))

# Register text message handler for chat (must be last - lowest priority)
# Handler checks inside to ignore commands (messages starting with "/")
router.message.register(chat.message_handler, F.text)
