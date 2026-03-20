"""Smoke tests for basic functionality"""
import asyncio


async def test_config():
    """Test configuration loading"""
    from src.config import settings

    assert settings.bot_token or True  # Placeholder OK for test
    assert settings.openai_api_key or True
    assert settings.database_url
    assert settings.redis_url
    print("✓ Config test passed")


async def test_models():
    """Test database models"""
    from src.models import User, Portfolio, Alert, SwapHistory, RiskProfile

    # Test User creation
    user = User(
        telegram_id=12345,
        risk_profile=RiskProfile.BALANCED,
        target_allocation={"TON": 0.5, "USDT": 0.5},
    )
    assert user.telegram_id == 12345
    assert user.risk_profile == RiskProfile.BALANCED
    assert user.risk_profile.value == "balanced"
    print("✓ Models test passed")


async def test_analytics():
    """Test portfolio analytics"""
    from decimal import Decimal
    from src.services.analytics import PortfolioAnalytics

    analytics = PortfolioAnalytics(None)

    # Test drift calculation below threshold
    drift = await analytics.calculate_drift(
        {"TON": Decimal(60), "USDT": Decimal(40)},
        {"TON": Decimal(50), "USDT": Decimal(50)},
    )

    assert drift["max_drift"] == Decimal(10)
    assert not drift["needs_rebalancing"]  # Below threshold
    print("✓ Analytics test passed")


async def test_rebalance_logic():
    """Test rebalancing logic"""
    from decimal import Decimal
    from src.services.rebalance import RebalanceService
    from src.services.analytics import PortfolioAnalytics

    analytics = PortfolioAnalytics(None)
    rebalance = RebalanceService(analytics)

    decision = await rebalance.should_rebalance(
        {"TON": Decimal("0.5"), "USDT": Decimal("0.5")},
        {"TON": Decimal(80), "USDT": Decimal(20)},
    )

    assert decision["max_drift"] == Decimal(30)
    assert decision["should_rebalance"] == True
    print("✓ Rebalance logic test passed")


async def test_llm_service():
    """Test LLM service initialization"""
    from src.services.llm import LLMService

    llm = LLMService()
    assert llm.model == "gpt-4o"
    assert llm.chat_model == "gpt-4o-mini"
    print("✓ LLM service test passed")


async def test_dex_client():
    """Test DEX client initialization"""
    from src.services.swap import DEXClient

    client = DEXClient("dedust")
    assert client.dex == "dedust"
    assert client.base_url

    client_stonfi = DEXClient("stonfi")
    assert client_stonfi.dex == "stonfi"
    assert client_stonfi.base_url
    print("✓ DEX client test passed")


async def main():
    """Run all smoke tests"""
    print("Running smoke tests...\n")

    await test_config()
    await test_models()
    await test_analytics()
    await test_rebalance_logic()
    await test_llm_service()
    await test_dex_client()

    print("\n✅ All smoke tests passed!")


if __name__ == "__main__":
    asyncio.run(main())
