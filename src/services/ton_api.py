"""TonAPI integration service"""
import asyncio
from decimal import Decimal
from logging import getLogger
from typing import Any

import aiohttp
from cachetools import TTLCache

from src.config import settings
from src.services.usage_tracker import UsageTracker, RequestTimer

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

    async def _get(self, endpoint: str, params: dict[str, Any] | None = None, user_id: int | None = None) -> dict[str, Any]:
        """Make GET request to TonAPI with rate limiting"""
        if not self.session:
            raise RuntimeError("TonAPIClient not initialized. Use async context manager.")

        # Apply rate limiting
        await self.rate_limiter.acquire()

        url = f"{self.base_url}/{endpoint}"

        # Track time manually
        import time as time_module
        start_time = time_module.time()

        async with self.session.get(url, headers=self._headers(), params=params) as response:
            elapsed_ms = int((time_module.time() - start_time) * 1000)
            status_code = response.status
            success = 200 <= status_code < 300

            if success:
                data = await response.json()
                # Log usage
                await UsageTracker.track_tonapi_request(
                    user_id=user_id,
                    endpoint=endpoint,
                    method="GET",
                    status_code=status_code,
                    response_time_ms=elapsed_ms,
                    success=success,
                )
                logger.info(f"TonAPI: GET {endpoint} - {status_code} in {elapsed_ms}ms")
                return data
            else:
                # Log error
                await UsageTracker.track_tonapi_request(
                    user_id=user_id,
                    endpoint=endpoint,
                    method="GET",
                    status_code=status_code,
                    response_time_ms=elapsed_ms,
                    success=False,
                    error_message=f"HTTP {status_code}",
                )
                logger.error(f"TonAPI error: GET {endpoint} - {status_code}")
                response.raise_for_status()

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

    async def get_portfolio(self, address: str, user_id: int | None = None) -> list[dict[str, Any]]:
        """Get all jettons for address"""
        try:
            logger.info(f"Fetching portfolio for address: {address[:10]}...{address[-6:]}")
            # Add currencies=usd parameter to get prices
            data = await self._get(f"accounts/{address}/jettons", params={"currencies": "usd"}, user_id=user_id)

            # TonAPI v2 returns 'balances' not 'jettons'
            jettons = data.get("balances", [])
            logger.info(f"TonAPI returned {len(jettons)} balances for {address[:10]}...")

            result = []

            for jetton in jettons:
                # Get balance (different for jettons with decimals)
                balance_str = jetton.get("balance", "0")
                jetton_info = jetton.get("jetton", {})
                decimals = jetton_info.get("decimals", 9)

                balance = Decimal(balance_str) / Decimal(10 ** decimals)
                if balance == 0:
                    continue

                # Get price from TonAPI v2 format: price.prices.USD
                price_usd = Decimal(0)
                try:
                    price_data = jetton.get("price", {})
                    if price_data and isinstance(price_data, dict):
                        prices_obj = price_data.get("prices", {})
                        if isinstance(prices_obj, dict) and "USD" in prices_obj:
                            price_usd = Decimal(str(prices_obj["USD"]))
                            logger.debug(f"Price from price.prices.USD: {price_usd}")
                except Exception as e:
                    logger.debug(f"Error extracting price for jetton: {e}")

                symbol = jetton_info.get("symbol", "UNKNOWN")

                # Get token image URL
                image_data = jetton_info.get("image", "")
                image_url = image_data if isinstance(image_data, str) else ""

                token_data = {
                    "token_address": jetton_info.get("address", ""),
                    "symbol": symbol,
                    "decimals": decimals,
                    "balance": balance,
                    "price_usd": price_usd,
                    "image": image_url,
                }

                logger.info(f"Token {symbol}: balance={balance}, price=${price_usd}")
                result.append(token_data)

            logger.info(f"Returning {len(result)} non-zero jettons")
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
            # For native TON, use rates endpoint with currencies param
            if token_address == "TON":
                data = await self._get("rates", params={"currencies": "usd", "tokens": "TON"})
                rates = data.get("rates", {})
                ton_data = rates.get("TON", {})
                prices = ton_data.get("prices", {})
                price = prices.get("USD", "0")
                logger.info(f"TON price from API: ${price}")
            else:
                # For jettons, use rates endpoint with token address
                data = await self._get("rates", params={"currencies": "usd", "tokens": token_address})
                rates = data.get("rates", {})
                # The response uses the token address as key
                # Try to find the price in the response
                price = "0"
                for token_key, token_data in rates.items():
                    if token_key in token_address or token_address in token_key:
                        prices = token_data.get("prices", {})
                        price = prices.get("USD", "0")
                        break

            result = Decimal(str(price))
            logger.info(f"Price for {token_address}: ${result}")

            # Cache result
            self.price_cache[token_address] = {"price": str(result)}

            return result
        except Exception as e:
            logger.error(f"Error fetching price for {token_address}: {e}")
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
