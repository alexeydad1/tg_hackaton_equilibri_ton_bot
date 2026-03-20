# Project Overview

## What It Does

DeFi Rebalancer + AI Financial Advisor — AI-агент в Telegram для автоматического управления крипто-портфелем на TON блокчейне. Агент анализирует портфель пользователя, принимает решения о ребалансировке, объясняет их на естественном языке и выполняет свопы через DEX — всё через диалог в Telegram.

**Core capabilities:**
- Analyzes portfolio composition via TonAPI (balances, prices, volatility)
- Makes rebalancing decisions based on rules + LLM
- Explains decisions in natural language (Russian/English)
- Executes swaps via DeDust/STON.fi with TON Connect
- Monitors portfolio in background and sends alerts

## Target Audience

**Primary users:**
1. **DeFi beginners** — have TON/USDT but don't understand portfolio management
2. **Long-term holders** — believe in TON but don't want constant monitoring
3. **Busy users** — have crypto but no time for analysis
4. **Risk-aware investors** — understand diversification importance

**Not for:**
- Day traders wanting manual control
- Single-token holders without diversification goals
- Users who don't trust automated financial decisions

**Geography:** Russian + English (scalable)

## Problem Solved

1. **Portfolio drift** — portfolio composition changes without user awareness, leading to unintended risk exposure
2. **Decision complexity** — DeFi requires constant monitoring, technical analysis, and understanding of DEX mechanics
3. **Entry barrier** — new users face steep learning curve for portfolio management tools

## Key Features

| Feature | Description | Priority |
|---------|-------------|----------|
| Portfolio Analysis | Fetch balances via TonAPI, calculate composition, track value | Critical |
| Rebalancing Logic | Rule-based engine + LLM for decisions on when/how to rebalance | Critical |
| Chat Interface | Natural language Q&A about portfolio, risks, and decisions | Critical |
| Swap Execution | Build and execute DEX transactions via TON Connect | Critical |
| Background Monitor | Track portfolio drift, send alerts when action needed | Critical |
| Risk Profiling | 3-question onboarding to set user risk tolerance | Important |

## MVP Scope (Hackathon)

**MVP includes all 5 core features:**
- TonAPI integration for prices and balances
- Basic rebalancing logic (target allocation, e.g., 50/50)
- LLM-powered chat for explanations
- DEX swap execution (DeDust or STON.fi)
- Background monitoring with alerts

**Post-hackathon ideas:**
- Multiple risk profiles (conservative, balanced, aggressive)
- Custom allocation targets (user-defined percentages)
- Portfolio history and performance tracking
- Multi-chain support (beyond TON)
- Advanced analytics dashboard (TMA)

## Out of Scope

- Trading features (buy/sell decisions — only rebalancing)
- Yield farming/staking optimization
- NFT handling
- Cross-chain operations
- Advanced technical indicators (beyond basic volatility)
- Social features (sharing, leaderboards)

## Success Metrics

- User can connect wallet and see portfolio analysis
- User receives rebalancing recommendation with explanation
- User can approve and execute swap via TON Connect
- Background monitoring sends at least one alert per day (if conditions met)
- Working MVP deployed and accessible by hackathon deadline (2025-03-25)
