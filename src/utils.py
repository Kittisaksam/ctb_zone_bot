"""Utility functions for the CDC Trading Bot."""

import pandas as pd


# Standard klines column names
KLINES_COLUMNS = [
    'time', 'open', 'high', 'low', 'close', 'volume',
    'close_time', 'quote_volume', 'trades',
    'taker_buy_base', 'taker_buy_quote', 'ignore'
]

# Numeric columns in klines data
NUMERIC_COLUMNS = ['open', 'high', 'low', 'close', 'volume']


def convert_klines_to_dataframe(klines: list) -> pd.DataFrame:
    """Convert raw klines data to DataFrame with proper types.

    Args:
        klines: List of kline data from Binance API

    Returns:
        DataFrame with OHLCV data and proper types
    """
    df = pd.DataFrame(klines, columns=KLINES_COLUMNS)

    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors='coerce')

    df['time'] = pd.to_datetime(df['time'], unit='ms')

    return df


def format_price(value: float, decimals: int = 2) -> str:
    """Format a price value with comma separators.

    Args:
        value: Price value to format
        decimals: Number of decimal places

    Returns:
        Formatted price string
    """
    return f"{value:,.{decimals}f}"


def calculate_candles_per_year(interval: str) -> int:
    """Calculate approximate number of candles per year for a timeframe.

    Args:
        interval: Timeframe string (e.g., '1d', '1h', '15m', '4h')

    Returns:
        Approximate number of candles per year
    """
    candles_per_year = {
        '1d': 365,
        '1h': 365 * 24,
        '15m': 365 * 24 * 4,
        '4h': 365 * 6,
    }
    return candles_per_year.get(interval, 1000)


def get_signal_strength(old_zone: str, new_zone: str) -> str:
    """Get signal strength based on zone transition.

    Args:
        old_zone: Previous CDC zone
        new_zone: Current CDC zone

    Returns:
        Strength description string
    """
    strong_transitions = {
        ('RED', 'GREEN'),    # Reversal
        ('BLUE', 'GREEN'),   # Rally confirmed
        ('GREEN', 'RED'),    # Reversal
        ('YELLOW', 'RED'),   # Dip confirmed
    }

    if (old_zone, new_zone) in strong_transitions:
        return "STRONG"
    return "MODERATE"


def load_json_state(filepath: str, default: dict = None) -> dict:
    """Load JSON state from file.

    Args:
        filepath: Path to JSON file
        default: Default value if file doesn't exist

    Returns:
        Loaded data or default value
    """
    import json
    import os

    if default is None:
        default = {}

    try:
        if os.path.exists(filepath):
            with open(filepath, 'r') as f:
                return json.load(f)
    except Exception:
        pass

    return default


def save_json_state(filepath: str, data: dict) -> bool:
    """Save JSON state to file.

    Args:
        filepath: Path to JSON file
        data: Data to save

    Returns:
        True if successful, False otherwise
    """
    import json
    import os

    try:
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
        return True
    except Exception:
        return False
