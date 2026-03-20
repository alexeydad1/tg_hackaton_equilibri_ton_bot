# Deployment

## Platform

**Type:** Self-hosted on user's server

**Why:** Full control, no cloud costs, existing infrastructure

**Stack:**
- Docker Compose for orchestration
- nginx (managed by user) for reverse proxy
- PostgreSQL + Redis in containers
- Application container

## Environment

**Single environment:** Production (MVP deploys directly to users)

**Future:** Add staging environment for testing

## Deployment Triggers

**Manual deployment:**
1. Build Docker image: `docker-compose build`
2. Stop containers: `docker-compose down`
3. Start containers: `docker-compose up -d`
4. Run migrations (if any)
5. Health check: `curl /health`

**TODO:** Automate with GitHub Actions (post-hackathon)

## URLs & Endpoints

- **Telegram Bot:** `@your_bot_handle` (via Telegram API)
- **Webhook:** `https://your-domain.com/webhook/telegram`
- **Health check:** `https://your-domain.com/health`

## Environment Variables

See `.env.example` in project root.

**Required variables:**
```bash
# Telegram
BOT_TOKEN=your_telegram_bot_token

# OpenAI
OPENAI_API_KEY=your_openai_api_key

# TON API
TONAPI_KEY=your_tonapi_key  # Optional for basic tier

# Database
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=ton_rebalancer
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password

# Redis
REDIS_HOST=redis
REDIS_PORT=6379

# App
ENVIRONMENT=production
LOG_LEVEL=INFO
```

## Monitoring

**Current status:** Not configured for MVP

**Planned (post-hackathon):**
- Application logs: JSON format to stdout
- Error tracking: Sentry or similar
- Metrics: Prometheus + Grafana
- Uptime monitoring: UptimeRobot or similar

## Docker Services

```yaml
services:
  app:
    build: .
    restart: always
    environment:
      - BOT_TOKEN=${BOT_TOKEN}
    depends_on:
      - postgres
      - redis

  postgres:
    image: postgres:16-alpine
    restart: always
    volumes:
      - postgres_data:/var/lib/postgresql/data
    environment:
      - POSTGRES_DB=ton_rebalancer
      - POSTGRES_PASSWORD=${POSTGRES_PASSWORD}

  redis:
    image: redis:7-alpine
    restart: always
    volumes:
      - redis_data:/data

volumes:
  postgres_data:
  redis_data:
```

## Backup Strategy

**Current:** None (MVP)

**Planned:**
- PostgreSQL: Daily `pg_dump` to remote storage
- Redis: Persistence enabled, snapshot to disk
- Configuration: Git (already done)

## Rollback Plan

1. Revert to previous Docker image: `docker-compose down && docker-compose up -d --previous-image`
2. Restore database from backup (if schema change)
3. Monitor logs for issues
4. If rollback fails: stop all containers, investigate manually

## Troubleshooting

**Bot not responding:**
1. Check logs: `docker-compose logs app`
2. Verify webhook: `curl https://api.telegram.org/bot<token>/getWebhookInfo`
3. Check connectivity to Telegram API

**Database connection failed:**
1. Verify PostgreSQL container: `docker-compose ps postgres`
2. Check logs: `docker-compose logs postgres`
3. Test connection: `docker-compose exec postgres psql -U postgres -d ton_rebalancer`

**High memory usage:**
1. Check Redis cache size: `docker-compose exec redis redis-cli INFO memory`
2. Monitor Telegram users: consider rate limiting
3. Review OpenAI API usage
