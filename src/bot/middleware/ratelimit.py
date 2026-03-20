"""Rate limiting middleware"""
import time
import asyncio
from collections import defaultdict
from logging import getLogger
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

logger = getLogger(__name__)


class RateLimitMiddleware(BaseMiddleware):
    """Simple in-memory rate limiting"""

    def __init__(self, limit: int = 10, window: int = 60):
        """
        Initialize rate limiter

        Args:
            limit: Max requests per window
            window: Time window in seconds
        """
        super().__init__()
        self.limit = limit
        self.window = window
        self.requests: defaultdict[int, list[float]] = defaultdict(list)

    async def __call__(
        self,
        handler,
        event: TelegramObject,
        data: dict,
    ):
        # Get user ID
        if hasattr(event, "from_user") and event.from_user:
            user_id = event.from_user.id
        else:
            return await handler(event, data)

        # Clean old requests
        now = time.time()
        cutoff = now - self.window

        # Remove requests outside window
        self.requests[user_id] = [
            req_time for req_time in self.requests[user_id]
            if req_time > cutoff
        ]

        # Check limit
        if len(self.requests[user_id]) >= self.limit:
            logger.warning(f"Rate limit exceeded for user {user_id}")
            # For commands, send message
            if hasattr(event, "answer"):
                await event.answer(
                    "⚠️ Слишком много запросов. Подождите минуту."
                )
            return  # Drop the request

        # Add current request
        self.requests[user_id].append(now)

        # Continue to handler
        return await handler(event, data)
