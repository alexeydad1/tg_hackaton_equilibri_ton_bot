# DeFi Rebalancer + AI Financial Advisor (TON)

AI-агент в Telegram для автоматического управления крипто-портфелем на TON блокчейне. Анализирует, советует и выполняет ребалансировку — всё через естественный диалог.

## Описание проекта

Бот для хакатона [AI Hackathon](https://identityhub.app/contests/ai-hackathon) от TON.

## Основные функции

**🔍 Анализ портфеля**
- Текущий состав и стоимость в реальном времени
- Процентное распределение активов
- AI-объяснение на простом языке (RU/EN)

**⚖️ Ребалансировка**
- Автоматический расчет отклонений от целевого распределения
- План свопов для возвращения к target allocation
- AI-обоснование рекомендаций
- Оценка комиссий и рисков

**⚠️ Управление рисками**
- Оценка риска портфеля (0-100)
- Проверка соответствия риск-профилю
- AI-рекомендации по снижению рисков

**📈 Мониторинг статуса**
- Отслеживание drift от целевой аллокации
- Напоминания о необходимости ребалансировки
- Алерты о критических отклонениях

**💬 AI-ассистент**
- Ответы на вопросы о портфеле (RU/EN)
- Объяснение рекомендаций
- Финансовая грамотность на простом языке

**🎯 Профили риска**
- 🛡️ Консервативный: 40% TON / 60% USDT
- ⚖️ Балансированный: 50% TON / 50% USDT
- 🚀 Агрессивный: 70% TON / 30% USDT

**📊 Статистика**
- LLM API использование (токены, стоимость)
- TonAPI запросы
- Стоимость в рублях с реальным курсом ЦБ РФ

**🌐 Мультиязычность**
- Полная поддержка Русский / English
- AI отвечает на выбранном языке

## Технологический стек

- **Backend:** Python 3.12+ + aiogram 3.x
- **Database:** PostgreSQL 16 + Redis 7
- **AI:** OpenAI GPT-4o
- **TON:** TonAPI + DeDust/STON.fi
- **Infrastructure:** Docker Compose (self-hosted)

## Разработка

### Требования
- Python 3.12+
- python3-venv
- Docker + Docker Compose (для продакшена)

### Локальная разработка

```bash
# 1. Установите системные зависимости (если нужно)
sudo apt install python3.12-venv

# 2. Создайте виртуальное окружение
python3 -m venv .venv

# 3. Активируйте его
source .venv/bin/activate  # Linux/macOS
# или
.venv\Scripts\activate  # Windows

# 4. Установите зависимости
pip install -r requirements.txt

# 5. Создайте .env файл
cp .env.example .env
# Отредактируйте .env с вашими ключами API

# 6. Запустите приложение
python -m src.main
```

### Docker (продакшен)

```bash
# Настройка окружения
cp .env.example .env
# Отредактируйте .env с вашими ключами

# Запуск контейнеров
docker-compose up -d

# Просмотр логов
docker-compose logs -f app

# Остановка
docker-compose down
```

## Деплой

Проект деплоится на собственном сервере через Docker Compose.

Подробнее в [Deployment Documentation](.claude/skills/project-knowledge/references/deployment.md)

## Документация

- [Обзор проекта](.claude/skills/project-knowledge/references/project.md)
- [Архитектура](.claude/skills/project-knowledge/references/architecture.md)
- [Паттерны разработки](.claude/skills/project-knowledge/references/patterns.md)
