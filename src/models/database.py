"""Database connection and session management"""
from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from src.config import settings

# Create async engine
engine = create_async_engine(
    settings.database_url,
    echo=settings.environment == "development",
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
)

# Create async session factory
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Get database session (dependency injection)"""
    async with async_session_maker() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db() -> None:
    """Initialize database tables"""
    from src.models.user import User  # noqa: F401
    from src.models.portfolio import Portfolio  # noqa: F401
    from src.models.alert import Alert  # noqa: F401
    from src.models.swap import SwapHistory  # noqa: F401
    from src.models.llm_usage import LLMUsage  # noqa: F401
    from src.models.tonapi_usage import TonAPIUsage  # noqa: F401

    from sqlalchemy import text

    # Import all models to register them with SQLAlchemy
    from sqlalchemy.orm import configure_mappers

    configure_mappers()

    # Create all tables
    from sqlalchemy.ext.asyncio import async_sessionmaker

    async with engine.begin() as conn:
        await conn.run_sync(
            lambda sync_conn: Base.metadata.create_all(
                sync_conn, checkfirst=True
            )
        )

    print("Database initialized successfully")


async def close_db() -> None:
    """Close database connections"""
    await engine.dispose()
    print("Database connections closed")


from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    """Base class for all models"""
    pass
