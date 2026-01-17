import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Configuration class for the trading bot."""

    # API Credentials
    BINANCE_API_KEY = os.getenv('BINANCE_API_KEY')
    BINANCE_API_SECRET = os.getenv('BINANCE_API_SECRET')

    # Trading Configuration
    TESTNET = os.getenv('TESTNET', 'true').lower() == 'true'
    SYMBOL = os.getenv('SYMBOL', 'BTCUSDT')
    TIMEFRAME = os.getenv('TIMEFRAME', '1d')

    # Risk Management
    STOP_LOSS_PERCENT = float(os.getenv('STOP_LOSS_PERCENT', '2.0'))
    POSITION_SIZE_PERCENT = float(os.getenv('POSITION_SIZE_PERCENT', '5.0'))

    # Bot Settings
    SLEEP_SECONDS = int(os.getenv('SLEEP_SECONDS', '60'))
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')

    # Backtesting Settings
    YEARS_BACK = int(os.getenv('YEARS_BACK', '3'))

    # Placeholder values for validation
    _PLACEHOLDERS = {'your_api_key_here', 'your_api_secret_here'}

    @classmethod
    def validate(cls):
        """Validate required API credentials are configured.

        Raises:
            ValueError: If API key or secret is not set or contains placeholder values
        """
        if not cls.BINANCE_API_KEY or cls.BINANCE_API_KEY in cls._PLACEHOLDERS:
            raise ValueError("BINANCE_API_KEY is not set in .env file")
        if not cls.BINANCE_API_SECRET or cls.BINANCE_API_SECRET in cls._PLACEHOLDERS:
            raise ValueError("BINANCE_API_SECRET is not set in .env file")
