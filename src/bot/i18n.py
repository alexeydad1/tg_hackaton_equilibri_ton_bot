"""Internationalization (i18n) module for multi-language support"""

# All user-facing messages in Russian and English
TRANSLATIONS = {
    # Welcome and onboarding
    "welcome": {
        "ru": "👋 Привет, {name}!\n\nЯ — твой AI-помощник для управления крипто-портфелем на TON.\n\n🔍 Что я умею:\n• Анализировать твой портфель\n• Советовать когда ребалансировать\n• Объяснять решения на простом языке\n\n🚀 Давай начнём!",
        "en": "👋 Hello {name}!\n\nI'm your AI assistant for managing crypto portfolio on TON blockchain.\n\n🔍 What I can do:\n• Analyze your portfolio\n• Advise when to rebalance\n• Explain decisions in simple language\n\n🚀 Let's get started!",
    },

    "select_risk_profile": {
        "ru": "Выбери риск-профиль для управления портфелем:\n\n• Консервативный — 40% TON, 60% стейблкоинов (минимальный риск)\n• Балансированный — 50% TON, 50% стейблкоинов (средний риск)\n• Агрессивный — 70% TON, 30% стейблкоинов (высокий риск, высокий доход)\n\nНажми кнопку ниже:",
        "en": "Select risk profile for portfolio management:\n\n• Conservative — 40% TON, 60% stablecoins (minimal risk)\n• Balanced — 50% TON, 50% stablecoins (moderate risk)\n• Aggressive — 70% TON, 30% stablecoins (high risk, high return)\n\nPress button below:",
    },

    # Risk profiles
    "risk_conservative": {
        "ru": "🛡️ Консервативный (40% TON / 60% USDT)",
        "en": "🛡️ Conservative (40% TON / 60% USDT)",
    },
    "risk_balanced": {
        "ru": "⚖️ Балансированный (50% TON / 50% USDT)",
        "en": "⚖️ Balanced (50% TON / 50% USDT)",
    },
    "risk_aggressive": {
        "ru": "🚀 Агрессивный (70% TON / 30% USDT)",
        "en": "🚀 Aggressive (70% TON / 30% USDT)",
    },

    # Commands
    "cmd_analyze": {
        "ru": "📊 Анализ портфеля",
        "en": "📊 Analyze portfolio",
    },
    "cmd_status": {
        "ru": "📈 Статус портфеля",
        "en": "📈 Portfolio status",
    },
    "cmd_risk": {
        "ru": "⚠️ Риски",
        "en": "⚠️ Risks",
    },
    "cmd_rebalance": {
        "ru": "⚖️ Ребалансировка",
        "en": "⚖️ Rebalancing",
    },
    "cmd_connect": {
        "ru": "🔗 Подключить кошелек",
        "en": "🔗 Connect wallet",
    },
    "cmd_chat": {
        "ru": "💬 AI помощник",
        "en": "💬 AI assistant",
    },
    "cmd_stats": {
        "ru": "📉 Статистика",
        "en": "📉 Statistics",
    },

    # Command messages
    "analyzing_portfolio": {
        "ru": "📊 Анализирую портфель...",
        "en": "📊 Analyzing portfolio...",
    },
    "assessing_risk": {
        "ru": "⚠️ Анализирую риски...",
        "en": "⚠️ Assessing risks...",
    },
    "rebalance_analysis": {
        "ru": "⚖️ Анализирую необходимость ребалансировки...",
        "en": "⚖️ Analyzing rebalancing need...",
    },
    "gathering_stats": {
        "ru": "📊 Собираю статистику...",
        "en": "📊 Gathering statistics...",
    },

    # Connect wallet
    "connect_title": {
        "ru": "🔗 Подключение кошелька",
        "en": "🔗 Connect wallet",
    },
    "connect_instructions": {
        "ru": "Чтобы анализировать твой портфель, мне нужен адрес твоего кошелька TON.\n\n⚠️ Важно:\n• Я никогда не прошу приватный ключ\n• Все действия требуют подтверждения через TON Connect\n• Я только читаю данные и предлагаю сделки\n\n📝 Введи адрес кошелька:\nФормат: UQ... или EQ... (48 символов)",
        "en": "To analyze your portfolio, I need your TON wallet address.\n\n⚠️ Important:\n• I never ask for private key\n• All actions require TON Connect confirmation\n• I only read data and suggest trades\n\n📝 Enter wallet address:\nFormat: UQ... or EQ... (48 characters)",
    },
    "wallet_connected": {
        "ru": "✅ Кошелек подключен!\n\nАдрес: {address}\n\nТеперь вы можете использовать:\n• /analyze — анализ портфеля\n• /status — текущий статус\n• /risk — оценка рисков\n• /rebalance — ребалансировка",
        "en": "✅ Wallet connected!\n\nAddress: {address}\n\nNow you can use:\n• /analyze — portfolio analysis\n• /status — current status\n• /risk — risk assessment\n• /rebalance — rebalancing",
    },
    "connect_cancel": {
        "ru": "❌ Подключение отменено.\n\nИспользуйте /connect чтобы начать заново.",
        "en": "❌ Connection cancelled.\n\nUse /connect to start over.",
    },

    # Risk profiles
    "risk_profile_conservative": {
        "ru": "🛡️ Консервативный",
        "en": "🛡️ Conservative",
    },
    "risk_profile_balanced": {
        "ru": "⚖️ Балансированный",
        "en": "⚖️ Balanced",
    },
    "risk_profile_aggressive": {
        "ru": "🚀 Агрессивный",
        "en": "🚀 Aggressive",
    },
    "risk_conservative_desc": {
        "ru": "🛡️ Консервативный\n\n📊 <b>Целевое распределение:</b>\n• 40% TON\n• 60% стейблкоинов (USDT)\n\n⚠️ <b>Риски:</b>\n• Минимальный риск потери капитала\n• Стабильный доход ниже",
        "en": "🛡️ Conservative\n\n📊 <b>Target allocation:</b>\n• 40% TON\n• 60% stablecoins (USDT)\n\n⚠️ <b>Risks:</b>\n• Minimal risk of capital loss\n• Lower stable returns",
    },
    "risk_balanced_desc": {
        "ru": "⚖️ Балансированный\n\n📊 <b>Целевое распределение:</b>\n• 50% TON\n• 50% стейблкоинов (USDT)\n\n⚠️ <b>Риски:</b>\n• Средний риск\n• Баланс роста и сохранения",
        "en": "⚖️ Balanced\n\n📊 <b>Target allocation:</b>\n• 50% TON\n• 50% stablecoins (USDT)\n\n⚠️ <b>Risks:</b>\n• Moderate risk\n• Balance of growth and preservation",
    },
    "risk_aggressive_desc": {
        "ru": "🚀 Агрессивный\n\n📊 <b>Целевое распределение:</b>\n• 70% TON\n• 30% стейблкоинов (USDT)\n\n⚠️ <b>Риски:</b>\n• Высокий риск потери капитала\n• Потенциально высокий доход",
        "en": "🚀 Aggressive\n\n📊 <b>Target allocation:</b>\n• 70% TON\n• 30% stablecoins (USDT)\n\n⚠️ <b>Risks:</b>\n• High risk of capital loss\n• Potentially high returns",
    },

    # Buttons
    "button_connect": {
        "ru": "🔗 Подключить кошелек",
        "en": "🔗 Connect wallet",
    },
    "button_cancel_connect": {
        "ru": "❌ Отмена",
        "en": "❌ Cancel",
    },
    "button_exit_chat": {
        "ru": "🚪 Выйти из чата",
        "en": "🚪 Exit chat",
    },

    # Error messages
    "error_no_wallet": {
        "ru": "❌ Сначала подключите кошелек:\n/connect",
        "en": "❌ Please connect wallet first:\n/connect",
    },
    "error_portfolio_empty": {
        "ru": "❌ Портфель пуст или не удалось получить данные.",
        "en": "❌ Portfolio is empty or data unavailable.",
    },
    "error_api": {
        "ru": "❌ Ошибка при получении данных. Попробуйте позже.",
        "en": "❌ Error fetching data. Please try again later.",
    },

    # Statistics
    "stats_title": {
        "ru": "📊 Статистика использования",
        "en": "📊 Usage statistics",
    },
    "stats_llm": {
        "ru": "🤖 <b>LLM Usage (последние 7 дней)</b>\n\n📊 Запросов: {requests}\n🔢 Токенов: {tokens}\n💰 Стоимость: {cost_rub:.2f} ₽ (${cost_usd:.4f})\n⏱️ Сред. время: {time}мс\n\n<b>По типам:</b>\n{types}",
        "en": "🤖 <b>LLM Usage (last 7 days)</b>\n\n📊 Requests: {requests}\n🔢 Tokens: {tokens}\n💰 Cost: {cost_rub:.2f} ₽ (${cost_usd:.4f})\n⏱️ Avg time: {time}ms\n\n<b>By type:</b>\n{types}",
    },
    "stats_no_data": {
        "ru": "\n🤖 <b>LLM Usage:</b> Нет данных\n",
        "en": "\n🤖 <b>LLM Usage:</b> No data\n",
    },

    # Language
    "language_select": {
        "ru": "🌐 Выберите язык / Select language",
        "en": "🌐 Select language / Выберите язык",
    },
    "language_selected": {
        "ru": "✅ Язык изменен на Русский!\n\nВы можете изменить его в любое время через /language",
        "en": "✅ Language changed to English!\n\nYou can change it anytime through /language",
    },

    # Help
    "help_text": {
        "ru": """📚 <b>Справка</b>

<b>Основные команды:</b>
/start — Начать работу / Настроить профиль
/connect — Подключить кошелек TON
/analyze — Анализ портфеля
/status — Текущий статус
/risk — Оценка рисков
/rebalance — План ребалансировки
/chat — AI помощник
/stats — Статистика использования
/language — Сменить язык (RU/EN)

<b>Как это работает:</b>
1. Выбираете риск-профиль (консервативный/балансированный/агрессивный)
2. Подключаете кошелек TON
3. Бот анализирует портфель в реальном времени
4. Получаете рекомендации по ребалансировке

<b>Технологии:</b>
• TonAPI v2 для данных блокчейна TON
• OpenAI GPT-4o для AI-аналитики
• PostgreSQL для хранения данных""",
        "en": """📚 <b>Help</b>

<b>Main commands:</b>
/start — Get started / Setup profile
/connect — Connect TON wallet
/analyze — Portfolio analysis
/status — Current status
/risk — Risk assessment
/rebalance — Rebalancing plan
/chat — AI assistant
/stats — Usage statistics
/language — Switch language (RU/EN)

<b>How it works:</b>
1. Select risk profile (conservative/balanced/aggressive)
2. Connect your TON wallet
3. Bot analyzes portfolio in real-time
4. Get rebalancing recommendations

<b>Technology:</b>
• TonAPI v2 for TON blockchain data
• OpenAI GPT-4o for AI analytics
• PostgreSQL for data storage""",
    },
}


def t(key: str, language: str = "ru", **kwargs) -> str:
    """
    Get translated message by key and language

    Args:
        key: Translation key from TRANSLATIONS
        language: "ru" or "en"
        **kwargs: Variables for string formatting (e.g., {name}, {address})

    Returns:
        Translated and formatted message
    """
    translation = TRANSLATIONS.get(key, {}).get(language, key)

    # Format with provided kwargs
    try:
        return translation.format(**kwargs)
    except KeyError as e:
        logger.warning(f"Missing placeholder in translation '{key} for language '{language}': {e}")
        return translation
    except Exception as e:
        logger.error(f"Error formatting translation '{key}': {e}")
        return translation
