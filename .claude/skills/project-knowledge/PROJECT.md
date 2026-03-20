# Project Knowledge

## Project Overview
- **Name**: DeFi Rebalancer + AI Financial Advisor (TON)
- **Status**: Development
- **Deadline**: 2025-03-25 (Hackathon)
- **Created**: 2025-03-21

## Tech Stack
- **Language**: Python 3.12+
- **Framework**: aiogram 3.x (Telegram bot)
- **Database**: PostgreSQL 16, Redis 7
- **Infrastructure**: Docker Compose (self-hosted)
- **AI**: OpenAI GPT-4o
- **TON**: TonAPI, DeDust/STON.fi

## Architecture
See `references/architecture.md` for detailed architecture.

Key components:
- Telegram Bot Layer (aiogram)
- Service Layer (business logic)
- External APIs (TonAPI, DEX, OpenAI)
- Background Workers (monitoring, alerts)

## Development Standards
- Async/await for all I/O
- Service layer pattern
- Error handling with custom exceptions
- Conventional commits

## CI/CD
- Manual deployment via Docker Compose
- Future: GitHub Actions (post-hackathon)

## Environment Variables
See `.env.example` in project root.

Required:
- BOT_TOKEN (Telegram)
- OPENAI_API_KEY
- TONAPI_KEY (optional)
- POSTGRES_PASSWORD

## Quick Links
- [Project Overview](references/project.md)
- [Architecture](references/architecture.md)
- [Patterns](references/patterns.md)
- [Deployment](references/deployment.md)
