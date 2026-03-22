"""Swap history model"""
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from sqlalchemy import BigInteger, Enum as SQLEnum, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.models.database import Base


class SwapStatus(str, Enum):
    """Swap status"""
    PENDING = "pending"
    CONFIRMED = "confirmed"
    FAILED = "failed"


class SwapHistory(Base):
    """Swap history model"""

    __tablename__ = "swap_history"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    from_token: Mapped[str] = mapped_column(String(48), nullable=False)
    to_token: Mapped[str] = mapped_column(String(48), nullable=False)
    amount_in: Mapped[Decimal] = mapped_column(Numeric(36, 18), nullable=False)
    amount_out: Mapped[Decimal] = mapped_column(Numeric(36, 18), nullable=True)
    tx_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[SwapStatus] = mapped_column(
        SQLEnum(SwapStatus), default=SwapStatus.PENDING, nullable=False
    )
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), nullable=False)

    def __repr__(self) -> str:
        return f"<SwapHistory(id={self.id}, user_id={self.user_id}, from={self.from_token}, to={self.to_token})>"
