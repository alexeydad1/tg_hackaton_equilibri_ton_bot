"""TonAPI integration service"""
import asyncio
from decimal import Decimal
from logging import getLogger
from typing import Any

import aiohttp
from cachetools import TTLCache

from src.config import settings

logger = getLogger(__name__)


class TonAPIRateLimiter:
    """Rate limiter for TonAPI (1 request per second on free tier)"""

    def __init__(self, rate: float = 1.0):
        """
        Initialize rate limiter

        Args:
            rate: Minimum seconds between requests (default: 1.0 for free tier)
        """
        self.rate = rate
        self.last_request = 0.0
        self.semaphore = asyncio.Semaphore(1)  # Ensure sequential requests

    async def acquire(self) -> None:
        """Wait until rate limit allows next request"""
        async with self.semaphore:
            now = asyncio.get_event_loop().time()
            time_since_last = now - self.last_request

            if time_since_last < self.rate:
                wait_time = self.rate - time_since_last
                logger.debug(f"Rate limiting: waiting {wait_time:.2f}s")
                await asyncio.sleep(wait_time)

            self.last_request = asyncio.get_event_loop().time()


class TonAPIClient:
    """Client for TonAPI.io"""

    def __init__(self) -> None:
        self.base_url = "https://tonapi.io/v2"
        self.api_key: str | None = settings.tonapi_key
        self.session: aiohttp.ClientSession | None = None
        # Cache prices for 5 minutes
        self.price_cache: TTLCache[str, dict[str, Any]] = TTLCache(maxsize=100, ttl=300)
        # Rate limiter: 1 request per second for free tier
        self.rate_limiter = TonAPIRateLimiter(rate=1.0)

    async def __aenter__(self) -> "TonAPIClient":
        """Create aiohttp session"""
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, *args: Any) -> None:
        """Close aiohttp session"""
        if self.session:
            await self.session.close()

    def _headers(self) -> dict[str, str]:
        """Get request headers"""
        headers = {"Accept": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    async def _get(self, endpoint: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Make GET request to TonAPI with rate limiting"""
        if not self.session:
            raise RuntimeError("TonAPIClient not initialized. Use async context manager.")

        # Apply rate limiting
        await self.rate_limiter.acquire()

        url = f"{self.base_url}/{endpoint}"
        async with self.session.get(url, headers=self._headers(), params=params) as response:
            response.raise_for_status()
            return await response.json()

    async def get_balance(self, address: str) -> Decimal:
        """Get TON balance for address"""
        try:
            data = await self._get(f"accounts/{address}")
            balance_nano = data.get("balance", "0")
            return Decimal(balance_nano) / Decimal(1e9)
        except Exception as e:
            logger.error(f"Error fetching balance for {address}: {e}", exc_info=True)
            return Decimal(0)

    async def get_jetton_balance(
        self, address: str, jetton_address: str
    ) -> Decimal:
        """Get jetton balance for address"""
        try:
            data = await self._get(f"accounts/{address}/jettons/{jetton_address}")
            balance = data.get("balance", "0")
            return Decimal(balance) / Decimal(1e9)
        except Exception as e:
            logger.error(f"Error fetching jetton balance: {e}", exc_info=True)
            return Decimal(0)

    async def get_portfolio(self, address: str) -> list[dict[str, Any]]:
        """Get all jettons for address"""
        try:
            data = await self._get(f"accounts/{address}/jettons")
            jettons = data.get("jettons", [])
            result = []

            for jetton in jettons:
                balance = Decimal(jetton.get("balance", "0")) / Decimal(1e9)
                if balance == 0:
                    continue

                result.append({
                    "token_address": jetton.get("address", ""),
                    "symbol": jetton.get("jetton", {}).get("symbol", "UNKNOWN"),
                    "decimals": jetton.get("jetton", {}).get("decimals", 9),
                    "balance": balance,
                    "price_usd": Decimal(jetton.get("price", {}).get("prices", [])[0] if jetton.get("price") else 0),
                })

            return result
        except Exception as e:
            logger.error(f"Error fetching portfolio: {e}", exc_info=True)
            return []

    async def get_token_price(self, token_address: str) -> Decimal:
        """Get token price in USD"""
        # Check cache
        if token_address in self.price_cache:
            return Decimal(self.price_cache[token_address].get("price", "0"))

        try:
            data = await self._get(f"rates/{token_address}")
            price = data.get("rates", [{}])[0].get("price", "0")
            result = Decimal(price)

            # Cache result
            self.price_cache[token_address] = {"price": str(result)}

            return result
        except Exception as e:
            logger.error(f"Error fetching price for {token_address}: {e}", exc_info=True)
            return Decimal(0)

    async def get_jetton_info(self, address: str) -> dict[str, Any]:
        """Get jetton metadata"""
        try:
            data = await self._get(f"jettons/{address}")
            return {
                "address": data.get("address", ""),
                "symbol": data.get("symbol", ""),
                "name": data.get("name", ""),
                "decimals": data.get("decimals", 9),
                "image": data.get("image", {}),
            }
        except Exception as e:
            logger.error(f"Error fetching jetton info: {e}", exc_info=True)
            return {}


# Global client instance
_tonapi_client: TonAPIClient | None = None


async def get_tonapi() -> TonAPIClient:
    """Get or create TonAPI client"""
    global _tonapi_client

    if _tonapi_client is None:
        _tonapi_client = TonAPIClient()
        await _tonapi_client.__aenter__()

    return _tonapi_client


async def close_tonapi() -> None:
    """Close TonAPI client"""
    global _tonapi_client

    if _tonapi_client:
        await _tonapi_client.__aexit__(None, None, None)
        _tonapi_client = None
