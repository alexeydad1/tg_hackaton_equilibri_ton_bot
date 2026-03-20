# DeFi Rebalancer + AI Financial Advisor (TON)

AI-агент в Telegram для автоматического управления крипто-портфелем на TON блокчейне. Анализирует, советует и выполняет ребалансировку — всё через естественный диалог.

## Описание проекта

Бот для хакатона [AI Hackathon](https://identityhub.app/contests/ai-hackathon) от TON.

**Ключевые возможности:**
- 🔍 Анализ портфеля через TonAPI (балансы, цены, волатильность)
- 🧠 Принятие решений о ребалансировке (правила + LLM)
- 💬 Объяснения на естественном языке (русский/английский)
- ⚡ Выполнение свопов через DEX (DeDust/STON.fi)
- 📊 Фоновый мониторинг с алёртами

## Технологический стек

- **Backend:** Python 3.12+ + aiogram 3.x
- **Database:** PostgreSQL 16 + Redis 7
- **AI:** OpenAI GPT-4o
- **TON:** TonAPI + DeDust/STON.fi
- **Infrastructure:** Docker Compose (self-hosted)

## Разработка

### Требования
- Python 3.12+
- Docker + Docker Compose
- PostgreSQL 16
- Redis 7

### Структура проекта
```
src/
├── bot/          # Telegram bot (aiogram)
├── services/     # Business logic
├── models/       # DB models
├── workers/      # Background monitoring
└── config.py     # Settings
```

### Настройка окружения
```bash
cp .env.example .env
# Отредактируйте .env с вашими ключами
docker-compose up -d
```

## Деплой

Проект деплоится на собственном сервере через Docker Compose.

Подробнее в [Deployment Documentation](.claude/skills/project-knowledge/references/deployment.md)

## Документация

- [Обзор проекта](.claude/skills/project-knowledge/references/project.md)
- [Архитектура](.claude/skills/project-knowledge/references/architecture.md)
- [Паттерны разработки](.claude/skills/project-knowledge/references/patterns.md)
