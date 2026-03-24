"""User model"""
from datetime import datetime, timezone
from enum import Enum
from sqlalchemy import BigInteger, Enum as SQLEnum, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from src.models.database import Base


class RiskProfile(str, Enum):
    """User risk profile"""
    CONSERVATIVE = "conservative"
    BALANCED = "balanced"
    AGGRESSIVE = "aggressive"


class User(Base):
    """User model"""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True, nullable=False)
    wallet_address: Mapped[str | None] = mapped_column(String(48), nullable=True)
    risk_profile: Mapped[RiskProfile] = mapped_column(
        SQLEnum(RiskProfile), default=RiskProfile.BALANCED, nullable=False
    )
    target_allocation: Mapped[dict] = mapped_column(JSON, nullable=False)  # {"TON": 0.5, "USDT": 0.5}
    language: Mapped[str] = mapped_column(String(2), default="ru", nullable=False)  # "ru" or "en"
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None), nullable=False)

    def __repr__(self) -> str:
        return f"<User(id={self.id}, telegram_id={self.telegram_id}, wallet={self.wallet_address})>"
