"""User middleware - ensure user exists in database"""
from typing import Any, Callable, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import get_session, User


class UserMiddleware(BaseMiddleware):
    """Ensure user exists in database"""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        # Get user from event
        if hasattr(event, "from_user"):
            telegram_id = event.from_user.id
        else:
            return await handler(event, data)

        # Get database session
        session: AsyncSession = data.get("session")
        if not session:
            return await handler(event, data)

        # Get or create user
        from sqlalchemy import select

        result = await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()

        if not user:
            # Create new user
            user = User(
                telegram_id=telegram_id,
                risk_profile="balanced",
                target_allocation={"TON": 0.5, "USDT": 0.5},
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)

        # Add user to data
        data["user"] = user

        return await handler(event, data)
