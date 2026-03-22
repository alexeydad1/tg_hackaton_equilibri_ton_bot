"""User middleware - ensure user exists in database"""
from logging import getLogger
from typing import Any, Callable, Awaitable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message
from aiogram.types.callback_query import CallbackQuery

from src.models import async_session_maker, User, RiskProfile

logger = getLogger(__name__)


async def get_or_create_user(telegram_id: int) -> User:
    """Get or create user from database"""
    from sqlalchemy import select

    async with async_session_maker() as session:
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

        # Detach from session to avoid lazy loading issues
        # We need to create a new User object with the data
        from sqlalchemy.orm import make_transient

        session.expunge(user)  # Detach from session

    return user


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

        # Get or create user (don't use context manager)
        try:
            user = await get_or_create_user(telegram_id)
        except Exception as e:
            logger.error(f"Error getting user {telegram_id}: {e}", exc_info=True)
            return await handler(event, data)

        # Add user to data
        data["user"] = user

        return await handler(event, data)
