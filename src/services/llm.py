"""LLM service for natural language processing"""
import asyncio
import time
from decimal import Decimal
from logging import getLogger
from typing import Any

from openai import AsyncOpenAI

from src.config import settings
from src.services.usage_tracker import RequestTimer, UsageTracker

logger = getLogger(__name__)


# OpenAI pricing per 1M tokens (as of 2025)
# Prices in USD
MODEL_PRICING = {
    "gpt-4o": {
        "prompt": 2.50,
        "completion": 10.00,
    },
    "gpt-4o-mini": {
        "prompt": 0.15,
        "completion": 0.60,
    },
    "gpt-4-turbo": {
        "prompt": 10.00,
        "completion": 30.00,
    },
    "gpt-3.5-turbo": {
        "prompt": 0.50,
        "completion": 1.50,
    },
}


class LLMService:
    """OpenAI GPT integration for chat and explanations"""

    def __init__(self) -> None:
        self.client = AsyncOpenAI(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url
        )
        self.model = "gpt-4o"  # For reasoning
        self.chat_model = "gpt-4o-mini"  # For faster chat
        self.rate_limit_semaphore = asyncio.Semaphore(35)  # 35 requests per minute
        self.request_timestamps = []  # Track request times for rate limiting

    async def _acquire_rate_limit(self) -> None:
        """Acquire rate limit slot - wait if needed"""
        current_time = time.time()

        # Remove timestamps older than 1 minute
        self.request_timestamps = [t for t in self.request_timestamps if current_time - t < 60]

        # If we've hit the limit, wait
        if len(self.request_timestamps) >= 35:
            wait_time = 60 - (current_time - self.request_timestamps[0])
            if wait_time > 0:
                logger.warning(f"LLM rate limit reached, waiting {wait_time:.1f}s")
                await asyncio.sleep(wait_time)
                # Clean up old timestamps after waiting
                current_time = time.time()
                self.request_timestamps = [t for t in self.request_timestamps if current_time - t < 60]

        # Add current timestamp
        self.request_timestamps.append(current_time)

    def _calculate_cost(self, model: str, prompt_tokens: int, completion_tokens: int) -> float:
        """Calculate LLM request cost in USD"""
        pricing = MODEL_PRICING.get(model, MODEL_PRICING["gpt-4o-mini"])

        prompt_cost = (prompt_tokens / 1_000_000) * pricing["prompt"]
        completion_cost = (completion_tokens / 1_000_000) * pricing["completion"]

        return float(prompt_cost + completion_cost)

    async def generate_portfolio_explanation(
        self,
        portfolio: dict[str, Any],
        risk_assessment: dict[str, Any],
        language: str = "ru",
        user_id: int | None = None,
    ) -> str:
        # Rate limiting
        await self._acquire_rate_limit()
        """
        Generate natural language explanation of portfolio status

        Args:
            portfolio: Portfolio allocation data
            risk_assessment: Risk assessment result
            language: "ru" or "en"
            user_id: User ID for usage tracking

        Returns:
            Natural language explanation
        """
        tokens_data = portfolio.get("tokens", {})
        total_value = portfolio.get("total_value_usd", Decimal(0))

        # Build context
        tokens_desc = []
        for symbol, data in tokens_data.items():
            tokens_desc.append(
                f"- {symbol}: {data.get('balance', 0)} (${data.get('value_usd', 0)} = {data.get('percentage', 0)}%)"
            )

        context = f"""
Portfolio: ${total_value}
Composition:
{chr(10).join(tokens_desc)}

Risk Assessment:
- Score: {risk_assessment.get('score', 'N/A')}/100
- Level: {risk_assessment.get('level', 'N/A')}
- Matches profile: {risk_assessment.get('matches_profile', False)}
- Recommendation: {risk_assessment.get('recommendation', '')}
        """.strip()

        prompt = self._get_explanation_prompt(language, context)

        try:
            with RequestTimer() as timer:
                response = await self.client.chat.completions.create(
                    model=self.chat_model,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a helpful crypto portfolio assistant. Explain clearly and concisely.",
                        },
                        {"role": "user", "content": prompt},
                    ],
                    max_tokens=500,
                )

            # Log usage
            logger.info(f"LLM response: user_id={user_id}, has_usage={response.usage is not None}, timer={timer.elapsed_ms}ms")
            if user_id and response.usage:
                # Use API cost if available, otherwise calculate
                cost = getattr(response.usage, "cost_request", None)
                if cost is None:
                    cost = self._calculate_cost(
                        self.chat_model,
                        response.usage.prompt_tokens,
                        response.usage.completion_tokens
                    )

                await UsageTracker.track_llm_request(
                    user_id=user_id,
                    request_type="portfolio_explanation",
                    model=self.chat_model,
                    usage_data={
                        "prompt_tokens": response.usage.prompt_tokens,
                        "completion_tokens": response.usage.completion_tokens,
                        "total_tokens": response.usage.total_tokens,
                    },
                    response_time_ms=timer.elapsed_ms,
                    cost_usd=float(cost) if cost else 0,
                )

            return response.choices[0].message.content or "Unable to generate explanation."

        except Exception as e:
            logger.error(f"LLM error in generate_portfolio_explanation: {e}", exc_info=True)
            return f"Portfolio value: ${total_value}. Risk: {risk_assessment.get('level', 'UNKNOWN')}."

    async def generate_rebalance_recommendation(
        self,
        decision: dict[str, Any],
        portfolio: dict[str, Any],
        language: str = "ru",
        user_id: int | None = None,
    ) -> str:
        """
        Generate explanation for rebalancing recommendation

        Args:
            decision: Rebalancing decision from RebalanceService
            portfolio: Current portfolio data
            language: "ru" or "en"
            user_id: User ID for usage tracking

        Returns:
            Natural language recommendation
        """
        # Rate limiting
        await self._acquire_rate_limit()

        should_rebalance = decision.get("should_rebalance", False)
        reasoning = decision.get("reasoning", "")
        max_drift = decision.get("max_drift", 0)

        swaps = decision.get("swaps", [])
        swap_desc = []
        for swap in swaps[:3]:  # Limit to 3 swaps
            swap_desc.append(
                f"- Swap {swap.get('amount_usd', 0)} {swap.get('from_token', '?')} → {swap.get('to_token', '?')}"
            )

        context = f"""
Should rebalance: {should_rebalance}
Max drift: {max_drift}%
Reasoning: {reasoning}

Proposed swaps:
{chr(10).join(swap_desc) if swap_desc else 'None'}

Portfolio value: ${portfolio.get('total_value_usd', 0)}
        """.strip()

        prompt = self._get_rebalance_prompt(language, context)

        try:
            with RequestTimer() as timer:
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a DeFi advisor. Explain rebalancing decisions clearly. Always mention risks.",
                        },
                        {"role": "user", "content": prompt},
                    ],
                    max_tokens=600,
                )

            # Log usage
            logger.info(f"LLM response: user_id={user_id}, has_usage={response.usage is not None}, timer={timer.elapsed_ms}ms")
            if user_id and response.usage:
                # Use API cost if available, otherwise calculate
                cost = getattr(response.usage, "cost_request", None)
                if cost is None:
                    cost = self._calculate_cost(
                        self.model,
                        response.usage.prompt_tokens,
                        response.usage.completion_tokens
                    )

                await UsageTracker.track_llm_request(
                    user_id=user_id,
                    request_type="rebalance_recommendation",
                    model=self.model,
                    usage_data={
                        "prompt_tokens": response.usage.prompt_tokens,
                        "completion_tokens": response.usage.completion_tokens,
                        "total_tokens": response.usage.total_tokens,
                    },
                    response_time_ms=timer.elapsed_ms,
                    cost_usd=float(cost) if cost else 0,
                )

            return response.choices[0].message.content or reasoning

        except Exception as e:
            logger.error(f"LLM error in generate_rebalance_recommendation: {e}", exc_info=True)
            return reasoning

    async def chat(
        self,
        message: str,
        context: dict[str, Any],
        language: str = "ru",
        history: list[dict[str, str]] | None = None,
        user_id: int | None = None,
    ) -> str:
        # Rate limiting
        await self._acquire_rate_limit()
        """
        Handle general chat queries

        Args:
            message: User message
            context: User and portfolio context
            language: "ru" or "en"
            history: Conversation history (optional)
            user_id: User ID for usage tracking

        Returns:
            LLM response
        """
        system_prompt = self._get_chat_system_prompt(language)

        # Build user message with context
        user_context = f"""
User question: {message}

Context:
- Risk profile: {context.get('risk_profile', 'UNKNOWN')}
- Portfolio value: ${context.get('total_value_usd', 0)}
- Drift from target: {context.get('max_drift', 0)}%
- Last rebalance: {context.get('last_rebalance', 'Never')}
        """.strip()

        messages = [
            {"role": "system", "content": system_prompt},
        ]

        # Add history if available
        if history:
            messages.extend(history[-6:])  # Last 3 exchanges

        messages.append({"role": "user", "content": user_context})

        try:
            with RequestTimer() as timer:
                response = await self.client.chat.completions.create(
                    model=self.chat_model,
                    messages=messages,
                    max_tokens=400,
                )

            # Log usage
            logger.info(f"LLM chat response: user_id={user_id}, has_usage={response.usage is not None}, timer={timer.elapsed_ms}ms")
            if user_id and response.usage:
                # Use API cost if available, otherwise calculate
                cost = getattr(response.usage, "cost_request", None)
                if cost is None:
                    cost = self._calculate_cost(
                        self.chat_model,
                        response.usage.prompt_tokens,
                        response.usage.completion_tokens
                    )

                await UsageTracker.track_llm_request(
                    user_id=user_id,
                    request_type="chat",
                    model=self.chat_model,
                    usage_data={
                        "prompt_tokens": response.usage.prompt_tokens,
                        "completion_tokens": response.usage.completion_tokens,
                        "total_tokens": response.usage.total_tokens,
                    },
                    response_time_ms=timer.elapsed_ms,
                    cost_usd=float(cost) if cost else 0,
                )

            return response.choices[0].message.content or "I couldn't understand that. Try asking about your portfolio, risks, or rebalancing."

        except Exception as e:
            logger.error(f"LLM error in chat: {e}", exc_info=True)
            return "Sorry, I'm having trouble processing that right now. Please try again."

    def _get_explanation_prompt(self, language: str, context: str) -> str:
        """Get prompt for portfolio explanation"""
        if language == "ru":
            return f"""Объясни текущее состояние портфеля на русском языке.

Данные:
{context}

Объясни:
1. Сколько чего в портфеле
2. Какой уровень риска
3. Насколько это соответствует профилю инвестора
4. Что можно улучшить

Будь кратким (2-3 предложения), но информативным."""
        else:
            return f"""Explain the current portfolio status in English.

Data:
{context}

Explain:
1. What's in the portfolio
2. Risk level
3. How well it matches the investor profile
4. What could be improved

Be concise (2-3 sentences) but informative."""

    def _get_rebalance_prompt(self, language: str, context: str) -> str:
        """Get prompt for rebalancing recommendation"""
        if language == "ru":
            return f"""Объясни рекомендацию по ребалансировке на русском языке.

Данные:
{context}

Объясни:
1. Почему нужно (или не нужно) ребалансировать
2. Какие риски учитывать
3. Что будет если не ребалансировать

Будь четким и обоснованным."""
        else:
            return f"""Explain the rebalancing recommendation in English.

Data:
{context}

Explain:
1. Why (or why not) to rebalance
2. Risks to consider
3. Consequences of not rebalancing

Be clear and well-reasoned."""

    def _get_chat_system_prompt(self, language: str) -> str:
        """Get system prompt for chat"""
        if language == "ru":
            return """Ты — полезный AI-помощник для управления крипто-портфелем на TON.

Твоя задача — отвечать на вопросы о портфеле, рисках и ребалансировке.

Правила:
- Отвечай на русском языке
- Будь кратким и по делу
- Объясняй сложные понятия простым языком
- Всегда упоминай риски при финансовых решениях
- Если не знаешь ответа — скажи честно
- Не давай финансовых гарантий

На вопросы не связанные с крипто/DeFi — вежливо перенаправляй к теме бота."""
        else:
            return """You are a helpful AI assistant for managing crypto portfolios on TON.

Your job is to answer questions about portfolios, risks, and rebalancing.

Rules:
- Respond in English
- Be concise and to the point
- Explain complex concepts simply
- Always mention risks for financial decisions
- If you don't know — admit it honestly
- Never give financial guarantees

For non-crypto/DeFi questions — politely redirect to the bot's topic."""


# Global LLM service instance
_llm_service: LLMService | None = None


def get_llm_service() -> LLMService:
    """Get or create LLM service"""
    global _llm_service

    if _llm_service is None:
        _llm_service = LLMService()

    return _llm_service
