"""Alert model"""
from datetime import datetime, timezone
from enum import Enum
from sqlalchemy import BigInteger, Boolean, Enum as SQLEnum, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.models.database import Base


class AlertType(str, Enum):
    """Alert types"""
    REBALANCE = "rebalance"
    PRICE_CHANGE = "price_change"
    NEWS = "news"
    HIGH_VOLATILITY = "high_volatility"


class Alert(Base):
    """Alert model"""

    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    alert_type: Mapped[AlertType] = mapped_column(SQLEnum(AlertType), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    sent_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), nullable=False)
    acknowledged: Mapped[bool] = mapped_column(default=False, nullable=False)

    def __repr__(self) -> str:
        return f"<Alert(id={self.id}, user_id={self.user_id}, type={self.alert_type})>"
