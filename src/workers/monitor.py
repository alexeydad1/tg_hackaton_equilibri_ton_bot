"""Background monitoring worker for portfolio drift"""
import asyncio
import logging
from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from src.models import async_session_maker, User
from src.services.analytics import PortfolioAnalytics
from src.services.rebalance import RebalanceService
from src.services.llm import get_llm_service
from src.services.ton_api import get_tonapi
from src.workers.alerts import AlertQueue

logger = logging.getLogger(__name__)


class PortfolioMonitor:
    """Background monitoring for portfolio drift"""

    def __init__(self) -> None:
        self.scheduler = AsyncIOScheduler()
        self.alert_queue = AlertQueue()
        self.running = False

    async def start(self) -> None:
        """Start monitoring scheduler"""
        if self.running:
            logger.warning("Monitor already running")
            return

        # Schedule portfolio check every hour
        self.scheduler.add_job(
            self.check_all_portfolios,
            "interval",
            hours=1,
            id="check_portfolios",
            replace_existing=True,
        )

        self.scheduler.start()
        self.running = True
        logger.info("Portfolio monitor started")

    async def stop(self) -> None:
        """Stop monitoring scheduler"""
        if not self.running:
            return

        self.scheduler.shutdown()
        self.running = False
        logger.info("Portfolio monitor stopped")

    async def check_all_portfolios(self) -> None:
        """Check all users' portfolios for drift"""
        logger.info("Checking portfolios...")

        try:
            async with async_session_maker() as session:
                # Get all users with connected wallets
                from sqlalchemy import select

                result = await session.execute(
                    select(User).where(User.wallet_address.isnot(None))
                )
                users = result.scalars().all()

                logger.info(f"Checking {len(users)} users")

                # Process sequentially or with very limited concurrency due to TonAPI rate limit (1 req/sec)
                import asyncio

                # Note: TonAPI free tier = 1 request/second, so we use minimal concurrency
                semaphore = asyncio.Semaphore(2)  # Max 2 concurrent checks to be safe

                async def check_with_semaphore(user):
                    async with semaphore:
                        try:
                            await self.check_user_portfolio(user)
                        except Exception as e:
                            logger.error(f"Error checking user {user.telegram_id}: {e}", exc_info=True)

                # Run all checks concurrently
                await asyncio.gather(*[check_with_semaphore(user) for user in users], return_exceptions=True)

            logger.info("Portfolio check completed")

        except Exception as e:
            logger.error(f"Error in portfolio check: {e}", exc_info=True)

    async def check_user_portfolio(self, user: User) -> None:
        """
        Check single user's portfolio and send alert if needed

        Args:
            user: User model instance
        """
        if not user.wallet_address:
            return

        try:
            # Get services
            tonapi = await get_tonapi()
            analytics = PortfolioAnalytics(tonapi)
            rebalance_service = RebalanceService(analytics)

            # Fetch portfolio
            portfolio_data = await tonapi.get_portfolio(user.wallet_address)

            if not portfolio_data:
                return

            # Calculate allocation
            allocation = await analytics.calculate_portfolio_allocation(portfolio_data)

            # Calculate current percentages
            current_pct = {}
            for symbol, data in allocation.get("tokens", {}).items():
                current_pct[symbol] = data.get("percentage", 0)

            # Calculate drift
            target_pct = {k: v * 100 for k, v in user.target_allocation.items()}
            drift_analysis = await analytics.calculate_drift(current_pct, target_pct)

            needs_rebalance = drift_analysis.get("needs_rebalancing", False)

            if needs_rebalance:
                await self.send_alert(user, allocation, drift_analysis)

        except Exception as e:
            logger.error(f"Error checking portfolio for user {user.telegram_id}: {e}", exc_info=True)

    async def send_alert(
        self,
        user: User,
        allocation: dict,
        drift_analysis: dict,
    ) -> None:
        """
        Send alert to user about portfolio drift

        Args:
            user: User to alert
            allocation: Current portfolio allocation
            drift_analysis: Drift analysis results
        """
        try:
            llm = get_llm_service()

            # Generate alert message with LLM
            max_drift = drift_analysis.get("max_drift", 0)

            prompt = f"""
Сгенерируй короткое уведомление о ребалансировке портфеля.

Данные:
- Стоимость портфеля: ${allocation.get('total_value_usd', 0)}
- Максимальное отклонение: {max_drift}%
- Порог ребалансировки: {drift_analysis.get('threshold', 15)}%

Напиши 1-2 предложения:
1. Сообщи о проблеме
2. Попроси выполнить /rebalance

Будь кратким и дружелюбным.
            """.strip()

            message = await llm.chat(
                prompt,
                {
                    "risk_profile": user.risk_profile.value,
                    "total_value_usd": allocation.get("total_value_usd", 0),
                    "max_drift": max_drift,
                },
                language="ru",
            )

            # Add to alert queue
            await self.alert_queue.add_alert(
                user.telegram_id,
                "rebalance",
                message,
            )

            logger.info(f"Alert queued for user {user.telegram_id}")

        except Exception as e:
            logger.error(f"Error sending alert: {e}", exc_info=True)


# Global monitor instance
_monitor: PortfolioMonitor | None = None


def get_monitor() -> PortfolioMonitor:
    """Get or create monitor instance"""
    global _monitor

    if _monitor is None:
        _monitor = PortfolioMonitor()

    return _monitor
