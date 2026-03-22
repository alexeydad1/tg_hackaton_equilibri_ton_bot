"""LLM usage statistics model"""
from datetime import datetime, timezone
from sqlalchemy import BigInteger, ForeignKey, Integer, String, Text, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from src.models.database import Base


class LLMUsage(Base):
    """LLM API usage statistics"""

    __tablename__ = "llm_usage"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    request_type: Mapped[str] = mapped_column(String(50), nullable=False)  # chat, portfolio_explanation, rebalance_recommendation
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cost_usd: Mapped[float] = mapped_column(Numeric(10, 6), default=0)  # Стоимость в USD
    response_time_ms: Mapped[int] = mapped_column(Integer, nullable=True)  # Время ответа в мс
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), nullable=False
    )

    def __repr__(self) -> str:
        return f"<LLMUsage(id={self.id}, type={self.request_type}, tokens={self.total_tokens})>"
