"""DEX swap integration service (DeDust / STON.fi)"""
import asyncio
from decimal import Decimal
from typing import Any

import aiohttp


class DEXClient:
    """Client for DEX swaps (DeDust / STON.fi)"""

    def __init__(self, dex: str = "dedust") -> None:
        self.dex = dex  # "dedust" or "stonfi"
        self.base_url = self._get_base_url()
        self.session: aiohttp.ClientSession | None = None

    def _get_base_url(self) -> str:
        """Get DEX API base URL"""
        if self.dex == "stonfi":
            return "https://api.ston.fi/v1"
        return "https://api.dedust.io/v2"  # DeDust default

    async def __aenter__(self) -> "DEXClient":
        """Create aiohttp session"""
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, *args: Any) -> None:
        """Close aiohttp session"""
        if self.session:
            await self.session.close()

    async def _get(self, endpoint: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Make GET request to DEX API"""
        if not self.session:
            raise RuntimeError("DEXClient not initialized. Use async context manager.")

        url = f"{self.base_url}/{endpoint}"
        async with self.session.get(url, params=params) as response:
            response.raise_for_status()
            return await response.json()

    async def _post(self, endpoint: str, data: dict[str, Any]) -> dict[str, Any]:
        """Make POST request to DEX API"""
        if not self.session:
            raise RuntimeError("DEXClient not initialized. Use async context manager.")

        url = f"{self.base_url}/{endpoint}"
        async with self.session.post(url, json=data) as response:
            response.raise_for_status()
            return await response.json()

    async def get_swap_quote(
        self,
        from_token: str,
        to_token: str,
        amount: Decimal,
    ) -> dict[str, Any]:
        """
        Get swap quote from DEX

        Args:
            from_token: Source token address
            to_token: Destination token address
            amount: Amount to swap (in token units, not USD)

        Returns:
            Quote with estimated output and minimum output
        """
        try:
            if self.dex == "stonfi":
                return await self._get_stonfi_quote(from_token, to_token, amount)
            else:
                return await self._get_dedust_quote(from_token, to_token, amount)

        except Exception as e:
            print(f"Error fetching quote from {self.dex}: {e}")
            return {
                "success": False,
                "error": str(e),
                "from_token": from_token,
                "to_token": to_token,
                "amount_in": str(amount),
            }

    async def _get_stonfi_quote(
        self, from_token: str, to_token: str, amount: Decimal
    ) -> dict[str, Any]:
        """Get quote from STON.fi"""
        data = await self._post(
            "quote",
            {
                "offer_address": from_token,
                "ask_address": to_token,
                "offer_amount": str(int(amount * Decimal(1e9))),  # Convert to nano
                "slippage": "0.01",  # 1% slippage
            },
        )

        return {
            "success": True,
            "dex": "stonfi",
            "from_token": from_token,
            "to_token": to_token,
            "amount_in": str(amount),
            "amount_out": str(Decimal(data.get("minimum_ask", "0")) / Decimal(1e9)),
            "minimum_out": str(Decimal(data.get("minimum_ask", "0")) / Decimal(1e9)),
            "price_impact": data.get("price_impact", "0"),
        }

    async def _get_dedust_quote(
        self, from_token: str, to_token: str, amount: Decimal
    ) -> dict[str, Any]:
        """Get quote from DeDust"""
        # DeDust API might differ - this is a simplified version
        params = {
            "from": from_token,
            "to": to_token,
            "amount": str(int(amount * Decimal(1e9))),
            "slippage": "0.01",
        }

        data = await self._get("swap/rate", params)

        return {
            "success": True,
            "dex": "dedust",
            "from_token": from_token,
            "to_token": to_token,
            "amount_in": str(amount),
            "amount_out": str(Decimal(data.get("amount_out", "0")) / Decimal(1e9)),
            "minimum_out": str(Decimal(data.get("min_amount_out", "0")) / Decimal(1e9)),
            "price_impact": data.get("price_impact", "0"),
        }

    def build_swap_transaction(
        self,
        quote: dict[str, Any],
        user_wallet: str,
    ) -> dict[str, Any]:
        """
        Build swap transaction for TON Connect

        Args:
            quote: Quote from get_swap_quote
            user_wallet: User's wallet address

        Returns:
            Transaction data for TON Connect signing
        """
        if not quote.get("success"):
            raise ValueError(f"Invalid quote: {quote.get('error')}")

        from_token = quote.get("from_token")
        to_token = quote.get("to_token")
        amount_in = Decimal(quote.get("amount_in", "0"))

        # Build transaction (simplified - real implementation needs TON SDK)
        transaction = {
            "messages": [
                {
                    "address": self._get_router_address(),
                    "amount": str(amount_in * Decimal(1e9)),  # In nanoTON
                    "payload": self._build_swap_payload(from_token, to_token, quote),
                }
            ],
            "address": user_wallet,
            "dex": self.dex,
        }

        return transaction

    def _get_router_address(self) -> str:
        """Get DEX router contract address"""
        if self.dex == "stonfi":
            return "EQB...STONfi_ROUTER"  # TODO: Add real address
        return "EQD...DeDust_ROUTER"  # TODO: Add real address

    def _build_swap_payload(
        self, from_token: str, to_token: str, quote: dict[str, Any]
    ) -> str:
        """Build swap payload (simplified)"""
        # Real implementation needs TON cell builder
        return f"swap:{from_token}->{to_token}:{quote.get('amount_out')}"

    async def execute_swap(
        self,
        transaction: dict[str, Any],
        signature: str,
    ) -> dict[str, Any]:
        """
        Execute signed swap transaction

        Args:
            transaction: Transaction data
            signature: User's signature from TON Connect

        Returns:
            Transaction result with hash
        """
        # TODO: Implement real transaction execution through TON API or blockchain RPC
        # This is a placeholder for the hackathon MVP

        return {
            "success": True,
            "tx_hash": "pending..." + signature[:16],
            "dex": self.dex,
            "message": "Transaction submitted. Waiting for confirmation...",
        }

    async def wait_for_confirmation(
        self, tx_hash: str, timeout: int = 60
    ) -> dict[str, Any]:
        """
        Wait for transaction confirmation

        Args:
            tx_hash: Transaction hash
            timeout: Timeout in seconds

        Returns:
            Confirmation status
        """
        # TODO: Implement real blockchain polling
        await asyncio.sleep(2)  # Simulate waiting

        return {
            "success": True,
            "tx_hash": tx_hash,
            "confirmed": True,
        }


# Global DEX client instances
_dex_clients: dict[str, DEXClient] = {}


async def get_dex_client(dex: str = "dedust") -> DEXClient:
    """Get or create DEX client"""
    global _dex_clients

    if dex not in _dex_clients:
        client = DEXClient(dex)
        await client.__aenter__()
        _dex_clients[dex] = client

    return _dex_clients[dex]


async def close_dex_clients() -> None:
    """Close all DEX clients"""
    global _dex_clients

    for client in _dex_clients.values():
        await client.__aexit__(None, None, None)

    _dex_clients.clear()
