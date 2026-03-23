"""Rebalancing decision service"""
from decimal import Decimal
from typing import Any

from src.services.analytics import PortfolioAnalytics


class RebalanceService:
    """Rebalancing logic and decision making"""

    def __init__(self, analytics: PortfolioAnalytics) -> None:
        self.analytics = analytics

    async def should_rebalance(
        self,
        user_target: dict[str, Decimal],
        current_allocation: dict[str, Decimal],
    ) -> dict[str, Any]:
        """
        Decide if portfolio should be rebalanced

        Args:
            user_target: User's target allocation (e.g., {"TON": 0.5, "USDT": 0.5})
            current_allocation: Current allocation percentages (e.g., {"TON": 65, "USDT": 35})

        Returns:
            Decision with reasoning
        """
        # Convert target to percentages (as Decimal)
        target_pct = {k: Decimal(str(v)) * Decimal(100) for k, v in user_target.items()}

        # Calculate drift
        drift_analysis = await self.analytics.calculate_drift(
            current_allocation, target_pct
        )

        needs_rebalancing = drift_analysis["needs_rebalancing"]
        max_drift = drift_analysis["max_drift"]

        # Rule-based decision
        decision = {
            "should_rebalance": needs_rebalancing,
            "max_drift": max_drift,
            "threshold": drift_analysis["threshold"],
            "drift_details": drift_analysis["tokens"],
            "reasoning": self._generate_reasoning(drift_analysis, needs_rebalancing),
        }

        return decision

    async def generate_rebalance_plan(
        self,
        current_portfolio: list[dict[str, Any]],
        target_allocation: dict[str, Decimal],
        total_value_usd: Decimal,
    ) -> dict[str, Any]:
        """
        Generate rebalancing plan with specific swap amounts

        Args:
            current_portfolio: Current holdings
            target_allocation: Target percentages (0-1)
            total_value_usd: Total portfolio value in USD

        Returns:
            Rebalancing plan with swap instructions
        """
        # Calculate target values
        target_values = {}
        for token, target_pct in target_allocation.items():
            target_values[token] = total_value_usd * Decimal(str(target_pct))

        # Calculate current values and what to swap
        swaps = []
        current_values = {}

        for holding in current_portfolio:
            symbol = holding.get("symbol", "UNKNOWN")
            balance = holding.get("balance", Decimal(0))
            price_usd = holding.get("price_usd", Decimal(0))

            value_usd = balance * price_usd
            current_values[symbol] = value_usd

        # Determine swaps (simplified: sell over-weighted, buy under-weighted)
        to_sell = []  # Tokens to reduce
        to_buy = []   # Tokens to increase

        for token in target_allocation.keys():
            current = current_values.get(token, Decimal(0))
            target = target_values.get(token, Decimal(0))
            diff = current - target

            if diff > 0:
                # Have too much, sell
                to_sell.append({"token": token, "amount_usd": diff})
            elif diff < 0:
                # Need more, buy
                to_buy.append({"token": token, "amount_usd": abs(diff)})

        # Create swap pairs
        for sell_item in to_sell:
            for buy_item in to_buy:
                if buy_item["amount_usd"] > 0:
                    swap_amount = min(sell_item["amount_usd"], buy_item["amount_usd"])

                    if swap_amount > 0:
                        swaps.append({
                            "from_token": sell_item["token"],
                            "to_token": buy_item["token"],
                            "amount_usd": swap_amount.quantize(Decimal("0.01")),
                        })

                        # Update remaining amounts
                        sell_item["amount_usd"] -= swap_amount
                        buy_item["amount_usd"] -= swap_amount

        return {
            "total_value_usd": total_value_usd,
            "target_allocation": target_allocation,
            "current_values": current_values,
            "target_values": target_values,
            "swaps": swaps,
            "estimated_fees": self._estimate_fees(swaps),
        }

    def _estimate_fees(self, swaps: list[dict]) -> Decimal:
        """Estimate DEX swap fees (simplified)"""
        # Assume 0.3% fee per swap
        total_swap_value = sum(s.get("amount_usd", Decimal(0)) for s in swaps)
        fee_rate = Decimal("0.003")
        return (total_swap_value * fee_rate).quantize(Decimal("0.01"))

    def _generate_reasoning(
        self, drift_analysis: dict[str, Any], needs_rebalancing: bool
    ) -> str:
        """Generate human-readable reasoning for rebalancing decision"""
        max_drift = drift_analysis["max_drift"]
        threshold = drift_analysis["threshold"]

        if not needs_rebalancing:
            return f"Portfolio drift ({max_drift}%) is within acceptable range (≤{threshold}%). No rebalancing needed."

        # Identify problematic tokens
        problematic = []
        for token, data in drift_analysis["tokens"].items():
            if data["drift_abs"] >= threshold:
                direction = "overweight" if data["drift"] > 0 else "underweight"
                problematic.append(
                    f"{token} is {direction} by {data['drift_abs']}%"
                )

        reasoning = f"Maximum drift ({max_drift}%) exceeds threshold ({threshold}%). "
        if problematic:
            reasoning += "Issues: " + ", ".join(problematic) + ". "
        reasoning += "Rebalancing recommended to maintain target allocation."

        return reasoning
