"""User middleware - ensure user exists in database"""
from logging import getLogger
from typing import Any, Callable, Awaitable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message
from aiogram.types.callback_query import CallbackQuery

from src.models import async_session_maker, User, RiskProfile

logger = getLogger(__name__)


async def get_or_create_user(telegram_id: int) -> dict:
    """Get or create user from database"""
    from sqlalchemy import select

    session = async_session_maker()
    try:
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
            # Get user ID from the committed object without refresh
            # The user object now has the ID from RETURNING
            logger.info(f"Created new user: {telegram_id} with id={user.id}")

        # Create dict before closing session
        user_data = {
            "id": user.id,
            "telegram_id": user.telegram_id,
            "wallet_address": user.wallet_address,
            "risk_profile": user.risk_profile,
            "target_allocation": user.target_allocation,
        }
        return user_data
    finally:
        await session.close()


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

        # Try different event types
        if hasattr(event, "message") and event.message:
            # Update object with message
            from_user = event.message.from_user
        elif hasattr(event, "from_user"):
            # Message or CallbackQuery
            from_user = event.from_user
        elif isinstance(event, CallbackQuery):
            # CallbackQuery explicitly
            from_user = getattr(event, "from_user", None)
            if not from_user and hasattr(event, "message"):
                from_user = event.message.from_user if event.message else None

        # Always add user to data - middleware MUST provide this parameter
        telegram_id = None

        if from_user:
            telegram_id = from_user.id
            # Get or create user from database
            try:
                user_data = await get_or_create_user(telegram_id)
                data["user"] = user_data
                logger.info(f"Middleware: user_id={user_data.get('id')}, telegram_id={telegram_id}")
            except Exception as e:
                logger.error(f"Error getting user {telegram_id}: {e}", exc_info=True)
                # Create minimal user dict to avoid handler errors
                data["user"] = {
                    "id": None,
                    "telegram_id": telegram_id,
                    "wallet_address": None,
                    "risk_profile": "BALANCED",
                    "target_allocation": {"TON": 0.5, "USDT": 0.5},
                }
                logger.warning(f"Middleware: created dummy user with id=None for telegram_id={telegram_id}")
        else:
            # No from_user available - skip middleware for system events
            # Don't add user to data - handlers that don't need user should handle this
            logger.debug(f"No from_user in event {type(event).__name__}, skipping middleware")
            return await handler(event, data)
