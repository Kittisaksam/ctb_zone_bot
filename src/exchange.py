import logging
import time
from binance.client import Client
from binance.exceptions import BinanceAPIException
from config.settings import Settings

logger = logging.getLogger(__name__)


class BinanceAPI:
    """Wrapper for Binance API connection and operations."""

    def __init__(self):
        self.client = None
        self.last_call_time = 0.0

    def connect(self, public_only: bool = False) -> bool:
        """Initialize connection to Binance API.

        Args:
            public_only: If True, connect without API keys for public data only

        Returns:
            True if connection successful, False otherwise
        """
        try:
            if public_only:
                self.client = Client()
                logger.info("Connected to Binance (Public data only)")
                return True

            Settings.validate()
            if Settings.TESTNET:
                self.client = Client(
                    Settings.BINANCE_API_KEY,
                    Settings.BINANCE_API_SECRET,
                    testnet=True
                )
                logger.info("Connected to Binance Testnet")
            else:
                self.client = Client(
                    Settings.BINANCE_API_KEY,
                    Settings.BINANCE_API_SECRET
                )
                logger.info("Connected to Binance Production")
            return True

        except BinanceAPIException as e:
            logger.error(f"Failed to connect to Binance: {e}")
            return False
        except ValueError as e:
            logger.error(f"Configuration error: {e}")
            return False

    def _rate_limit_wait(self):
        """Ensure minimum time between API calls to respect rate limits."""
        current_time = time.time()
        time_since_last_call = current_time - self.last_call_time

        if time_since_last_call < Settings.SLEEP_SECONDS:
            wait_time = Settings.SLEEP_SECONDS - time_since_last_call
            logger.debug(f"Rate limit: waiting {wait_time:.1f} seconds")
            time.sleep(wait_time)

        self.last_call_time = time.time()

    def _make_api_call(self, func, *args, **kwargs):
        """Wrapper for API calls with rate limiting and error handling.

        Args:
            func: API function to call
            *args: Positional arguments for the API function
            **kwargs: Keyword arguments for the API function

        Returns:
            API response or None/empty value on error
        """
        self._rate_limit_wait()
        try:
            return func(*args, **kwargs)
        except BinanceAPIException as e:
            logger.error(f"API error: {e}")
            return None

    def get_klines(self, symbol: str, interval: str, limit: int = 500) -> list:
        """Fetch OHLCV candlestick data.

        Args:
            symbol: Trading pair (e.g., 'BTCUSDT')
            interval: Timeframe (e.g., '15m')
            limit: Number of candles to fetch (max 1000)

        Returns:
            List of candles [time, open, high, low, close, volume, ...] or empty list on error
        """
        result = self._make_api_call(
            self.client.get_klines,
            symbol=symbol,
            interval=interval,
            limit=limit
        )
        if result:
            logger.debug(f"Fetched {len(result)} candles for {symbol}")
        return result or []

    def get_current_price(self, symbol: str) -> float:
        """Get current price for a symbol.

        Args:
            symbol: Trading pair (e.g., 'BTCUSDT')

        Returns:
            Current price or 0.0 on error
        """
        ticker = self._make_api_call(self.client.get_symbol_ticker, symbol=symbol)
        if ticker:
            price = float(ticker['price'])
            logger.debug(f"Current price for {symbol}: {price}")
            return price
        return 0.0

    def place_order(self, symbol: str, side: str, quantity: float) -> dict:
        """Place an order.

        Args:
            symbol: Trading pair
            side: 'BUY' or 'SELL'
            quantity: Amount to trade

        Returns:
            Order response dict or empty dict on error
        """
        logger.info(f"Placing {side} order for {quantity} {symbol}")
        order = self._make_api_call(
            self.client.create_order,
            symbol=symbol,
            side=side,
            type='MARKET',
            quantity=quantity
        )
        if order:
            logger.info(f"Order executed: {order['orderId']}")
        return order or {}

    def get_open_orders(self, symbol: str) -> list:
        """Get all open orders for a symbol.

        Args:
            symbol: Trading pair

        Returns:
            List of open orders or empty list on error
        """
        result = self._make_api_call(self.client.get_open_orders, symbol=symbol)
        return result or []

    def get_account_balance(self) -> dict:
        """Get account balance for all assets.

        Returns:
            Dict mapping asset to free balance or empty dict on error
        """
        account = self._make_api_call(self.client.get_account)
        if account:
            return {
                item['asset']: float(item['free'])
                for item in account['balances']
                if float(item['free']) > 0
            }
        return {}
