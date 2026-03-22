"""Usage tracking service for LLM and TonAPI requests"""
import time
from logging import getLogger
from typing import Any

from src.models import async_session_maker
from src.models.llm_usage import LLMUsage
from src.models.tonapi_usage import TonAPIUsage

logger = getLogger(__name__)


class UsageTracker:
    """Track API usage statistics"""

    @staticmethod
    async def track_llm_request(
        user_id: int,
        request_type: str,
        model: str,
        usage_data: dict[str, Any],
        response_time_ms: int,
        cost_usd: float = 0,
    ) -> None:
        """Log LLM API request"""
        try:
            async with async_session_maker() as session:
                usage = LLMUsage(
                    user_id=user_id,
                    request_type=request_type,
                    model=model,
                    prompt_tokens=usage_data.get("prompt_tokens", 0),
                    completion_tokens=usage_data.get("completion_tokens", 0),
                    total_tokens=usage_data.get("total_tokens", 0),
                    cost_usd=cost_usd,
                    response_time_ms=response_time_ms,
                )
                session.add(usage)
                await session.commit()
                logger.debug(f"Logged LLM usage: {request_type} - {usage_data.get('total_tokens', 0)} tokens")
        except Exception as e:
            logger.error(f"Failed to log LLM usage: {e}", exc_info=True)

    @staticmethod
    async def track_tonapi_request(
        user_id: int | None,
        endpoint: str,
        method: str,
        status_code: int,
        response_time_ms: int | None = None,
        success: bool = True,
        error_message: str | None = None,
    ) -> None:
        """Log TonAPI request"""
        try:
            async with async_session_maker() as session:
                usage = TonAPIUsage(
                    user_id=user_id,
                    endpoint=endpoint,
                    method=method,
                    status_code=status_code,
                    response_time_ms=response_time_ms,
                    success=success,
                    error_message=error_message,
                )
                session.add(usage)
                await session.commit()
                logger.debug(f"Logged TonAPI request: {method} {endpoint} - {status_code}")
        except Exception as e:
            logger.error(f"Failed to log TonAPI usage: {e}", exc_info=True)

    @staticmethod
    async def get_llm_stats(user_id: int | None = None, days: int = 7) -> dict[str, Any]:
        """Get LLM usage statistics"""
        from sqlalchemy import func, select
        from datetime import timedelta

        try:
            async with async_session_maker() as session:
                cutoff_date = datetime.now() - timedelta(days=days)

                query = (
                    select(LLMUsage)
                    .where(LLMUsage.created_at >= cutoff_date)
                )

                if user_id:
                    query = query.where(LLMUsage.user_id == user_id)

                result = await session.execute(query)
                records = result.scalars().all()

                if not records:
                    return {
                        "total_requests": 0,
                        "total_tokens": 0,
                        "total_cost_usd": 0,
                        "avg_response_time_ms": 0,
                        "by_type": {},
                    }

                total_requests = len(records)
                total_tokens = sum(r.total_tokens for r in records)
                total_cost = sum(float(r.cost_usd) for r in records)
                avg_response_time = sum(r.response_time_ms or 0 for r in records) / total_requests

                # Group by request type
                by_type: dict[str, dict[str, Any]] = {}
                for r in records:
                    if r.request_type not in by_type:
                        by_type[r.request_type] = {
                            "count": 0,
                            "tokens": 0,
                            "cost": 0,
                        }
                    by_type[r.request_type]["count"] += 1
                    by_type[r.request_type]["tokens"] += r.total_tokens
                    by_type[r.request_type]["cost"] += float(r.cost_usd)

                return {
                    "total_requests": total_requests,
                    "total_tokens": total_tokens,
                    "total_cost_usd": round(total_cost, 6),
                    "avg_response_time_ms": round(avg_response_time, 2),
                    "by_type": by_type,
                }
        except Exception as e:
            logger.error(f"Failed to get LLM stats: {e}", exc_info=True)
            return {"error": str(e)}

    @staticmethod
    async def get_tonapi_stats(user_id: int | None = None, days: int = 7) -> dict[str, Any]:
        """Get TonAPI usage statistics"""
        from sqlalchemy import func, select
        from datetime import timedelta, datetime

        try:
            async with async_session_maker() as session:
                cutoff_date = datetime.now() - timedelta(days=days)

                query = (
                    select(TonAPIUsage)
                    .where(TonAPIUsage.created_at >= cutoff_date)
                )

                if user_id:
                    query = query.where(TonAPIUsage.user_id == user_id)

                result = await session.execute(query)
                records = result.scalars().all()

                if not records:
                    return {
                        "total_requests": 0,
                        "success_rate": 0,
                        "avg_response_time_ms": 0,
                        "by_endpoint": {},
                    }

                total_requests = len(records)
                success_count = sum(1 for r in records if r.success)
                success_rate = (success_count / total_requests * 100) if total_requests > 0 else 0
                avg_response_time = sum(
                    r.response_time_ms or 0 for r in records
                ) / total_requests

                # Group by endpoint
                by_endpoint: dict[str, dict[str, Any]] = {}
                for r in records:
                    if r.endpoint not in by_endpoint:
                        by_endpoint[r.endpoint] = {
                            "count": 0,
                            "success": 0,
                            "avg_time": 0,
                            "total_time": 0,
                        }
                    by_endpoint[r.endpoint]["count"] += 1
                    if r.success:
                        by_endpoint[r.endpoint]["success"] += 1
                    if r.response_time_ms:
                        by_endpoint[r.endpoint]["total_time"] += r.response_time_ms

                # Calculate average time per endpoint
                for ep in by_endpoint:
                    if by_endpoint[ep]["count"] > 0:
                        by_endpoint[ep]["avg_time"] = (
                            by_endpoint[ep]["total_time"] / by_endpoint[ep]["count"]
                        )

                return {
                    "total_requests": total_requests,
                    "success_rate": round(success_rate, 2),
                    "avg_response_time_ms": round(avg_response_time, 2),
                    "by_endpoint": by_endpoint,
                }
        except Exception as e:
            logger.error(f"Failed to get TonAPI stats: {e}", exc_info=True)
            return {"error": str(e)}


# Context manager for timing requests
class RequestTimer:
    """Context manager for timing API requests"""

    def __init__(self):
        self.start_time = 0
        self.end_time = 0
        self.elapsed_ms = 0

    def __enter__(self):
        self.start_time = time.time()
        return self

    def __exit__(self, *args):
        self.end_time = time.time()
        self.elapsed_ms = int((self.end_time - self.start_time) * 1000)
        return False
