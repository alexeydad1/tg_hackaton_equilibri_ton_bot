# Development Patterns

## Git Workflow

### Branch Structure
```
main      ← Production-ready code
dev       ← Integration branch (main development)
feature/* ← Feature branches
fix/*     ← Bugfix branches
```

### Branch Decision Criteria
- **main:** Only after MVP completion and testing
- **dev:** Default for all development
- **feature/*:** New features or significant refactors
- **fix/*:** Bug fixes

### Git Workflow Process
1. Create branch from `dev`: `git checkout -b feature/portfolio-analysis`
2. Implement and test locally
3. Commit with conventional commits: `feat: add portfolio analysis service`
4. Push to feature branch
5. After completion, merge to `dev`: `git checkout dev && git merge feature/portfolio-analysis`
6. Delete feature branch

### Testing Requirements per Branch
- **feature/**: Unit tests for new code, integration tests for APIs
- **fix/**: Regression test for the bug
- **dev**: All tests must pass before merge
- **main**: Full test suite + manual smoke test

### Security Gates
- **Pre-commit:** None (fast iteration for hackathon)
- **Pre-push:** Run tests (if configured)
- **Manual:** Review before deploying to production

## Code Patterns

*Filled during development as patterns emerge*

### Service Layer Pattern
All business logic in `services/`, not in handlers.

### Error Handling
```python
# Use custom exceptions
class TONAPIError(Exception):
    pass

# Handle gracefully in handlers
try:
    portfolio = await ton_api.get_portfolio(address)
except TONAPIError as e:
    await message.answer(f"Error fetching portfolio: {e}")
```

### Async/Await
All I/O operations must be async. Use `aiohttp`, `asyncpg`, `aiogram`.

## Testing Methods

*Filled during development*

### Unit Tests
- Mock external APIs (TonAPI, OpenAI, DEX)
- Test business logic in isolation

### Integration Tests
- Test against real APIs (use testnet when available)
- Test database operations

### E2E Tests
- Test complete user flows
- Use Telegram bot API for simulation

## Business Rules

*Filled during development*

### Rebalancing Rules
1. Check drift: if `|current_pct - target_pct| > threshold`, recommend action
2. Wait for LLM confirmation before recommending
3. Always ask user approval before executing swap

### Risk Profiling
1. Conservative: Target 40% TON / 60% USDT
2. Balanced: Target 50% TON / 50% USDT
3. Aggressive: Target 70% TON / 30% USDT

### Alert Thresholds
- Price change > 10% in 1 hour → alert
- Portfolio drift > 15% → alert
- High volatility detected → warning
