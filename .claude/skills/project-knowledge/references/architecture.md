# Architecture

## Tech Stack

### Backend
| Component | Technology | Why |
|-----------|------------|-----|
| **Language** | Python 3.12+ | Async support, rich ecosystem for AI/crypto |
| **Telegram Bot** | aiogram 3.x | Async, modern, excellent documentation |
| **LLM** | OpenAI API (GPT-4o) | Fast, reliable, good reasoning |
| **TON Integration** | tonapi-client-python, aiohttp | Official SDK, async HTTP |
| **DEX** | Direct REST API (DeDust/STON.fi) | Simplicity, no heavy dependencies |
| **Database** | PostgreSQL 16 | Portfolio history, user state |
| **Cache/Queue** | Redis 7 | Price caching, alert queue |
| **Scheduler** | apscheduler | Background monitoring tasks |
| **Config** | pydantic-settings | Type-safe env management |

### Frontend
- **MVP:** Pure Telegram bot (no UI framework)
- **Future:** TMA with React + @telegram-apps/sdk

### Infrastructure
- **Containerization:** Docker + Docker Compose
- **Deployment:** Self-hosted on user's server
- **Reverse Proxy:** nginx (managed by user)

## Project Structure

```
tg_hackaton_agents/
├── src/
│   ├── bot/
│   │   ├── __init__.py
│   │   ├── handlers/          # Telegram handlers
│   │   ├── keyboards/         # Reply keyboards
│   │   ├── middleware/        # Auth, state management
│   │   └── router.py          # Route configuration
│   ├── services/
│   │   ├── ton_api.py         # TonAPI wrapper
│   │   ├── rebalance.py       # Rebalancing logic
│   │   ├── swap.py            # DEX integration
│   │   ├── llm.py             # OpenAI client
│   │   └── analytics.py       # Portfolio analysis
│   ├── models/
│   │   ├── database.py        # DB models
│   │   ├── user.py            # User schema
│   │   └── portfolio.py       # Portfolio schema
│   ├── workers/
│   │   ├── monitor.py         # Background monitoring
│   │   └── alerts.py          # Alert sender
│   ├── config.py              # Settings
│   └── main.py                # Entry point
├── tests/
│   ├── unit/                  # Unit tests
│   ├── integration/           # Integration tests
│   └── e2e/                   # End-to-end tests
├── docker/
│   ├── Dockerfile
│   └── docker-compose.yml
├── docs/
│   └── api/                   # API documentation
└── .env.example               # Environment template
```

## Key Dependencies

```toml
# Core
aiogram = {version = "^3.0", extras = ["redis"]}
pydantic = "^2.0"
pydantic-settings = "^2.0"
python-dotenv = "^1.0"

# TON & Crypto
ton-api-client = "^1.0"
aiohttp = "^3.9"

# AI
openai = "^1.0"

# Database
sqlalchemy = "^2.0"
asyncpg = "^0.29"
redis = {version = "^5.0", extras = ["hiredis"]}

# Tasks
apscheduler = "^3.10"

# Utils
orjson = "^3.9"  # Fast JSON
```

## External Integrations

### TonAPI
- **Purpose:** Fetch balances, prices, transaction data
- **Rate limit:** 50K requests/day (free tier)
- **Cache:** 5-10 minutes for prices

### DeDust / STON.fi
- **Purpose:** Execute swaps, query pool reserves
- **Method:** REST API → build transaction → TON Connect

### OpenAI
- **Purpose:** Generate explanations, chat responses
- **Model:** GPT-4o (reasoning) + GPT-4o-mini (chat)
- **Rate limit:** Handle with retries

### Telegram
- **Bot API:** aiogram for webhook/polling
- **TON Connect:** WebApp integration for transaction signing

## Data Flow

```
User → Telegram Bot → Services ← External APIs
         ↓                    ↓
    Handlers         Database (PostgreSQL)
         ↓                    ↓
    LLM Service ← Cache (Redis)
         ↓
    Response → User
```

### Key Flows

**1. Portfolio Analysis**
```
User: /analyze
→ Handler → TonAPI (balances, prices)
→ Analytics (calculate composition)
→ LLM (generate explanation)
→ Response to user
```

**2. Rebalancing Decision**
```
User: Should I rebalance?
→ Handler → TonAPI (current state)
→ Rebalance Service (rules + check drift)
→ LLM (decision + reasoning)
→ Response with recommendation
```

**3. Swap Execution**
```
User: Approve rebalance
→ Handler → DEX API (build swap tx)
→ TON Connect (user signs)
→ Monitor (await confirmation)
→ Update portfolio state
```

**4. Background Monitoring**
```
Scheduler (every hour)
→ Fetch all users
→ For each: check portfolio drift
→ If threshold exceeded:
  → LLM (generate alert message)
  → Send Telegram notification
```

## Data Model

### Users
```sql
- id (bigint, PK)
- telegram_id (bigint, unique)
- wallet_address (varchar)
- risk_profile (enum: conservative, balanced, aggressive)
- target_allocation (jsonb)  // e.g., {"TON": 0.5, "USDT": 0.5}
- created_at (timestamp)
- updated_at (timestamp)
```

### Portfolios
```sql
- id (bigint, PK)
- user_id (bigint, FK)
- token_address (varchar)
- balance (numeric)
- value_usd (numeric)
- target_pct (numeric)
- current_pct (numeric)
- last_updated (timestamp)
```

### Alerts
```sql
- id (bigint, PK)
- user_id (bigint, FK)
- alert_type (enum: rebalance, price_change, news)
- message (text)
- sent_at (timestamp)
- acknowledged (boolean)
```

### SwapHistory
```sql
- id (bigint, PK)
- user_id (bigint, FK)
- from_token (varchar)
- to_token (varchar)
- amount_in (numeric)
- amount_out (numeric)
- tx_hash (varchar)
- status (enum: pending, confirmed, failed)
- created_at (timestamp)
```

## Security Considerations

- **API Keys:** Stored in `.env`, never in code
- **User Data:** Wallet addresses non-custodial (no private keys)
- **Rate Limiting:** Redis-based per-user limits
- **Input Validation:** All user inputs sanitized
- **Transaction Safety:** All swaps require explicit approval via TON Connect
