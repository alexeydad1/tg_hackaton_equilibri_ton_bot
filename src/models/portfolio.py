"""Portfolio model"""
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import BigInteger, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from src.models.database import Base


class Portfolio(Base):
    """Portfolio holdings model"""

    __tablename__ = "portfolios"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    token_address: Mapped[str] = mapped_column(String(48), nullable=False)
    token_symbol: Mapped[str] = mapped_column(String(16), nullable=False)
    balance: Mapped[Decimal] = mapped_column(Numeric(36, 18), default=0, nullable=False)
    value_usd: Mapped[Decimal] = mapped_column(Numeric(36, 2), default=0, nullable=False)
    target_pct: Mapped[Decimal] = mapped_column(Numeric(5, 4), default=0, nullable=False)  # 0.5000 = 50%
    current_pct: Mapped[Decimal] = mapped_column(Numeric(5, 4), default=0, nullable=False)
    last_updated: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), nullable=False)

    def __repr__(self) -> str:
        return f"<Portfolio(id={self.id}, user_id={self.user_id}, token={self.token_symbol}, balance={self.balance})>"
