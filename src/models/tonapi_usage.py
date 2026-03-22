"""TonAPI usage statistics model"""
from datetime import datetime, timezone
from sqlalchemy import BigInteger, ForeignKey, Integer, String, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from src.models.database import Base


class TonAPIUsage(Base):
    """TonAPI request statistics"""

    __tablename__ = "tonapi_usage"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    endpoint: Mapped[str] = mapped_column(String(200), nullable=False)  # /accounts, /rates, etc.
    method: Mapped[str] = mapped_column(String(10), nullable=False)  # GET, POST
    status_code: Mapped[int] = mapped_column(Integer, nullable=False)
    response_time_ms: Mapped[int] = mapped_column(Integer, nullable=True)
    success: Mapped[bool] = mapped_column(default=False, nullable=False)
    error_message: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), nullable=False
    )

    def __repr__(self) -> str:
        return f"<TonAPIUsage(id={self.id}, endpoint={self.endpoint}, status={self.status_code})>"
