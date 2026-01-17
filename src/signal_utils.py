"""Signal utilities for the CDC Trading Bot."""

import logging
import pandas as pd

from config.settings import Settings
from src.exchange import BinanceAPI
from src.indicators import Indicators
from src.utils import convert_klines_to_dataframe

logger = logging.getLogger(__name__)


def get_current_signal(symbol: str, interval: str = None, limit: int = 100):
    """Get current CDC Action Zone signal for a symbol.

    Args:
        symbol: Trading pair (e.g., 'BTCUSDT')
        interval: Timeframe (default: Settings.TIMEFRAME)
        limit: Number of candles to fetch

    Returns:
        Dict with symbol, zone, price, ema_fast, ema_slow or None on error
    """
    if interval is None:
        interval = Settings.TIMEFRAME

    try:
        exchange = BinanceAPI()
        exchange.connect(public_only=True)

        klines = exchange.get_klines(symbol, interval, limit)

        if not klines or len(klines) < 26:
            logger.error(f"Insufficient data for {symbol}")
            return None

        df = convert_klines_to_dataframe(klines)

        ema_fast = Indicators.calculate_ema(df, 12).iloc[-1]
        ema_slow = Indicators.calculate_ema(df, 26).iloc[-1]
        zone = Indicators.cdc_action_zone(df).iloc[-1]
        current_price = df['close'].iloc[-1]

        logger.info(f"{symbol}: Zone={zone}, Price={current_price:.2f}")

        return {
            'symbol': symbol,
            'zone': zone,
            'price': current_price,
            'ema_fast': ema_fast,
            'ema_slow': ema_slow
        }

    except Exception as e:
        logger.error(f"Error getting signal for {symbol}: {e}")
        return None


def get_multiple_signals(symbols: list, interval: str = None) -> list:
    """Get current signals for multiple symbols.

    Args:
        symbols: List of trading pairs
        interval: Timeframe (default: Settings.TIMEFRAME)

    Returns:
        List of signal dictionaries
    """
    signals = []
    for symbol in symbols:
        signal = get_current_signal(symbol, interval)
        if signal:
            signals.append(signal)
    return signals
