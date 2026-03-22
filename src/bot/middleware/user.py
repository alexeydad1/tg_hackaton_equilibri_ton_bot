"""User middleware - ensure user exists in database"""
from logging import getLogger
from typing import Any, Callable, Awaitable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject
from aiogram.types.callback_query import CallbackQuery

from src.models import async_session_maker, User, RiskProfile

logger = getLogger(__name__)


class UserMiddleware(BaseMiddleware):
    """Ensure user exists in database"""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        # Get user from event (works for both Message and CallbackQuery)
        from_user = None

        if hasattr(event, "from_user"):
            from_user = event.from_user
        elif isinstance(event, CallbackQuery) and hasattr(event, "message"):
            from_user = event.message.from_user

        if not from_user:
            return await handler(event, data)

        telegram_id = from_user.id

        # Get or create user
        async with async_session_maker() as session:
            from sqlalchemy import select

            result = await session.execute(
                select(User).where(User.telegram_id == telegram_id)
            )
            user = result.scalar_one_or_none()

            if not user:
                # Create new user
                user = User(
                    telegram_id=telegram_id,
                    risk_profile=RiskProfile.BALANCED,
                    target_allocation={"TON": 0.5, "USDT": 0.5},
                )
                session.add(user)
                await session.commit()
                await session.refresh(user)

                logger.info(f"Created new user: {telegram_id}")

        # Add user to data
        data["user"] = user

        return await handler(event, data)
