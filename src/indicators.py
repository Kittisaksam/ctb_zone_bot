import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)


class Indicators:
    """Technical indicator calculations for CDC trading strategy."""

    @staticmethod
    def calculate_ema(df: pd.DataFrame, period: int, column: str = 'close') -> pd.Series:
        """Calculate Exponential Moving Average."""
        return df[column].ewm(span=period, adjust=False).mean()

    @staticmethod
    def cdc_action_zone(df: pd.DataFrame) -> pd.Series:
        """Calculate CDC Action Zone V3.

        Zones:
        - GREEN: Buy zone (uptrend + price > fast EMA)
        - RED: Sell zone (downtrend + price < fast EMA)
        - YELLOW: Dip zone (uptrend + price <= fast EMA)
        - BLUE: Rally zone (downtrend + price >= fast EMA)

        Args:
            df: DataFrame with 'close' column

        Returns:
            Series with zone labels for each row
        """
        ema_fast = Indicators.calculate_ema(df, 12)
        ema_slow = Indicators.calculate_ema(df, 26)
        price = df['close']

        uptrend = ema_fast > ema_slow
        price_above_fast = price > ema_fast

        # Vectorized zone assignment
        zones = pd.Series(index=df.index, dtype=object)
        zones[uptrend & price_above_fast] = 'GREEN'
        zones[uptrend & ~price_above_fast] = 'YELLOW'
        zones[~uptrend & price_above_fast] = 'BLUE'
        zones[~uptrend & ~price_above_fast] = 'RED'

        return zones

    @staticmethod
    def macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9) -> dict:
        """Calculate MACD indicator.

        Args:
            df: DataFrame with 'close' column
            fast: Fast EMA period (default 12)
            slow: Slow EMA period (default 26)
            signal: Signal line EMA period (default 9)

        Returns:
            Dict with MACD line, Signal line, Histogram, and crossover signals
        """
        ema_fast = Indicators.calculate_ema(df, fast)
        ema_slow = Indicators.calculate_ema(df, slow)
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=signal, adjust=False).mean()
        histogram = macd_line - signal_line

        # Detect crossovers (need at least 2 periods)
        golden_cross = False
        death_cross = False
        if len(macd_line) >= 2:
            golden_cross = macd_line.iloc[-1] > signal_line.iloc[-1] and macd_line.iloc[-2] <= signal_line.iloc[-2]
            death_cross = macd_line.iloc[-1] < signal_line.iloc[-1] and macd_line.iloc[-2] >= signal_line.iloc[-2]

        return {
            'macd': macd_line,
            'signal': signal_line,
            'histogram': histogram,
            'golden_cross': golden_cross,
            'death_cross': death_cross
        }

    @staticmethod
    def zigzag(df: pd.DataFrame, depth: int = 7) -> dict:
        """Calculate ZigZag indicator to find swing highs and lows.

        Args:
            df: DataFrame with 'high' and 'low' columns
            depth: Number of candles on each side to check for pivot

        Returns:
            Dict with pivot highs/lows and nearest support/resistance levels
        """
        highs = df['high'].values
        lows = df['low'].values
        length = len(df)

        pivot_highs = Indicators._find_pivot_points(highs, length, depth, is_high=True)
        pivot_lows = Indicators._find_pivot_points(lows, length, depth, is_high=False)

        current_price = df['close'].iloc[-1]
        nearest_support = Indicators._find_nearest_level(pivot_lows, current_price, is_support=True)
        nearest_resistance = Indicators._find_nearest_level(pivot_highs, current_price, is_support=False)

        return {
            'pivot_highs': pivot_highs,
            'pivot_lows': pivot_lows,
            'nearest_support': nearest_support,
            'nearest_resistance': nearest_resistance,
            'price_near_support': Indicators._is_price_near_level(current_price, nearest_support),
            'price_near_resistance': Indicators._is_price_near_level(current_price, nearest_resistance)
        }

    @staticmethod
    def _find_pivot_points(prices: np.ndarray, length: int, depth: int, is_high: bool) -> list:
        """Find pivot high or low points."""
        pivots = []
        for i in range(depth, length - depth):
            is_pivot = True
            for j in range(i - depth, i + depth + 1):
                if j == i:
                    continue
                if is_high and prices[i] <= prices[j]:
                    is_pivot = False
                    break
                if not is_high and prices[i] >= prices[j]:
                    is_pivot = False
                    break
            if is_pivot:
                pivots.append({'index': i, 'price': prices[i]})
        return pivots

    @staticmethod
    def _find_nearest_level(pivots: list, current_price: float, is_support: bool) -> dict:
        """Find nearest support or resistance level from pivot points."""
        if not pivots:
            return None

        if is_support:
            candidates = [p for p in pivots if p['price'] < current_price]
            return max(candidates, key=lambda x: x['index']) if candidates else None
        else:
            candidates = [p for p in pivots if p['price'] > current_price]
            return min(candidates, key=lambda x: x['index']) if candidates else None

    @staticmethod
    def _is_price_near_level(current_price: float, level: dict, threshold: float = 0.01) -> bool:
        """Check if price is within threshold percentage of a level."""
        if not level:
            return False
        return abs(current_price - level['price']) / current_price < threshold

    @staticmethod
    def calculate_all(df: pd.DataFrame) -> dict:
        """
        Calculate all indicators for trading decisions.

        Args:
            df: DataFrame with OHLCV data

        Returns:
            Dict with all indicator values and signals
        """
        # CDC Action Zone
        zone = Indicators.cdc_action_zone(df)

        # MACD
        macd_data = Indicators.macd(df)

        # ZigZag
        zigzag_data = Indicators.zigzag(df)

        return {
            'zone': zone,
            'macd': macd_data,
            'zigzag': zigzag_data
        }
