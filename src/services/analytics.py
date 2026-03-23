"""Portfolio analytics service"""
from decimal import Decimal
from typing import Any

from src.services.ton_api import TonAPIClient


class PortfolioAnalytics:
    """Portfolio analysis and calculations"""

    def __init__(self, tonapi: TonAPIClient) -> None:
        self.tonapi = tonapi

    async def calculate_portfolio_allocation(
        self, portfolio: list[dict[str, Any]]
    ) -> dict[str, Any]:
        """
        Calculate portfolio allocation percentages

        Args:
            portfolio: List of token holdings from TonAPI

        Returns:
            Dict with allocation breakdown
        """
        if not portfolio:
            return {"tokens": {}, "total_value_usd": Decimal(0)}

        total_value = Decimal(0)
        tokens = {}

        for holding in portfolio:
            symbol = holding.get("symbol", "UNKNOWN")
            balance = holding.get("balance", Decimal(0))
            price_usd = holding.get("price_usd", Decimal(0))

            value_usd = balance * price_usd
            total_value += value_usd

            tokens[symbol] = {
                "balance": balance,
                "price_usd": price_usd,
                "value_usd": value_usd,
                "token_address": holding.get("token_address", ""),
            }

        # Calculate percentages
        allocation = {}
        for symbol, data in tokens.items():
            pct = (data["value_usd"] / total_value * 100) if total_value > 0 else Decimal(0)
            allocation[symbol] = {
                **data,
                "percentage": pct.quantize(Decimal("0.01")),
            }

        return {
            "tokens": allocation,
            "total_value_usd": total_value.quantize(Decimal("0.01")),
        }

    async def calculate_drift(
        self,
        current_allocation: dict[str, Decimal],
        target_allocation: dict[str, Decimal],
    ) -> dict[str, Any]:
        """
        Calculate portfolio drift from target

        Args:
            current_allocation: Current token percentages (e.g., {"TON": 60, "USDT": 40})
            target_allocation: Target percentages (e.g., {"TON": 50, "USDT": 50})

        Returns:
            Dict with drift analysis
        """
        drift_data = {}
        max_drift = Decimal(0)
        needs_rebalancing = False

        for token, target_pct in target_allocation.items():
            current_pct = current_allocation.get(token, Decimal(0))
            drift = current_pct - target_pct
            drift_abs = abs(drift)

            if drift_abs > max_drift:
                max_drift = drift_abs

            drift_data[token] = {
                "current": current_pct.quantize(Decimal("0.01")),
                "target": target_pct.quantize(Decimal("0.01")),
                "drift": drift.quantize(Decimal("0.01")),
                "drift_abs": drift_abs.quantize(Decimal("0.01")),
            }

        # Consider 15% drift as threshold for rebalancing
        threshold = Decimal(15)
        needs_rebalancing = max_drift >= threshold

        return {
            "tokens": drift_data,
            "max_drift": max_drift.quantize(Decimal("0.01")),
            "needs_rebalancing": needs_rebalancing,
            "threshold": threshold,
        }

    def get_volatility_score(
        self, price_history: list[Decimal]
    ) -> float:
        """
        Calculate volatility score from price history

        Args:
            price_history: List of historical prices

        Returns:
            Volatility score (0-100, higher = more volatile)
        """
        if len(price_history) < 2:
            return 0.0

        # Calculate standard deviation
        import statistics

        try:
            mean = statistics.mean(price_history)
            stdev = statistics.stdev(price_history)

            # Normalize to 0-100 scale
            volatility = (stdev / mean * 100) if mean > 0 else 0
            return min(float(volatility), 100.0)
        except statistics.StatisticsError:
            return 0.0

    def assess_risk_level(
        self,
        portfolio_allocation: dict[str, Any],
        user_risk_profile: str,
    ) -> dict[str, Any]:
        """
        Assess portfolio risk based on composition and user profile

        Args:
            portfolio_allocation: Current allocation from calculate_portfolio_allocation
            user_risk_profile: User's risk profile (conservative/balanced/aggressive or RiskProfile enum)

        Returns:
            Risk assessment
        """
        # Convert enum to string if needed
        if hasattr(user_risk_profile, "value"):
            user_risk_profile = user_risk_profile.value
        elif isinstance(user_risk_profile, str) and user_risk_profile.startswith("RiskProfile."):
            user_risk_profile = user_risk_profile.split(".", 1)[1]

        allocation = portfolio_allocation.get("tokens", {})

        # Calculate risk score based on token types
        # Simplified: TON is higher risk, stablecoins lower
        risk_score = 0.0
        total_value = portfolio_allocation.get("total_value_usd", Decimal(0))

        if total_value == 0:
            return {"score": 0, "level": "UNKNOWN", "recommendation": "Add funds to assess risk"}

        for token, data in allocation.items():
            value_usd = data.get("value_usd", Decimal(0))
            weight = float(value_usd / total_value)

            if token in ("USDT", "USDC", "jUSDT"):
                # Stablecoins - low risk
                token_risk = 10
            elif token == "TON":
                # Native token - medium risk
                token_risk = 50
            elif token == "stTON":
                # Staked TON - medium-high risk
                token_risk = 40
            else:
                # Other jettons - higher risk
                token_risk = 70

            risk_score += token_risk * weight

        # Determine risk level
        if risk_score < 25:
            level = "LOW"
        elif risk_score < 45:
            level = "MODERATE"
        elif risk_score < 65:
            level = "HIGH"
        else:
            level = "VERY_HIGH"

        # Check if matches user profile
        profile_targets = {
            "conservative": (0, 30),
            "balanced": (25, 55),
            "aggressive": (50, 100),
        }

        target_min, target_max = profile_targets.get(
            user_risk_profile, (25, 55)
        )

        matches_profile = target_min <= risk_score <= target_max

        return {
            "score": round(risk_score, 1),
            "level": level,
            "matches_profile": matches_profile,
            "recommendation": self._get_risk_recommendation(
                level, user_risk_profile, matches_profile
            ),
        }

    def _get_risk_recommendation(
        self, level: str, profile: str, matches: bool
    ) -> str:
        """Get risk recommendation based on assessment"""
        if matches:
            return f"Your portfolio risk ({level}) matches your {profile} profile."

        if profile == "conservative" and level != "LOW":
            return "Consider increasing stablecoin allocation to reduce risk."
        elif profile == "aggressive" and level in ("LOW", "MODERATE"):
            return "Consider increasing TON/exposure for higher returns."
        else:
            return f"Current risk ({level}) {'exceeds' if level in ('HIGH', 'VERY_HIGH') else 'is below'} your {profile} target."
