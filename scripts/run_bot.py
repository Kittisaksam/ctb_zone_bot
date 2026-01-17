#!/usr/bin/env python3
"""
CDC Trading Bot - Live Trading Mode

Run the bot with real trading operations (requires API keys).
Usage: python run_bot.py

WARNING: This will execute real trades on Binance!
Use TESTNET=true for safe testing.
"""

import logging
import signal
import sys
import time
import pandas as pd
from datetime import datetime
from config.settings import Settings
from src.exchange import BinanceAPI
from src.indicators import Indicators

# Configure logging
logging.basicConfig(
    level=Settings.LOG_LEVEL,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data/logs/bot.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


class TradingBot:
    """Main trading bot class implementing CDC Action Zone strategy."""

    def __init__(self):
        self.exchange = BinanceAPI()
        self.running = True
        self.current_position = None
        self.entry_price = None
        self.previous_zone = None

        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully."""
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.running = False

    def initialize(self) -> bool:
        """Initialize the bot and connect to exchange."""
        logger.info("=" * 60)
        logger.info("CDC TRADING BOT - LIVE TRADING MODE")
        logger.info("=" * 60)
        logger.info(f"Symbol: {Settings.SYMBOL}")
        logger.info(f"Timeframe: {Settings.TIMEFRAME}")
        logger.info(f"Testnet: {Settings.TESTNET}")
        logger.info(f"Stop Loss: {Settings.STOP_LOSS_PERCENT}%")
        logger.info(f"Position Size: {Settings.POSITION_SIZE_PERCENT}%")
        logger.info("=" * 60)

        # Validate API keys
        try:
            Settings.validate()
        except ValueError as e:
            logger.error(f"Configuration error: {e}")
            logger.error("Please set BINANCE_API_KEY and BINANCE_API_SECRET in .env file")
            return False

        if not self.exchange.connect():
            logger.error("Failed to connect to exchange")
            return False

        # Fetch initial account balance
        balance = self.exchange.get_account_balance()
        logger.info(f"Account balance: {balance}")
        logger.info("=" * 60)
        logger.warning("WARNING: This bot will execute REAL trades!")
        if Settings.TESTNET:
            logger.info("Running on TESTNET - Safe for testing")
        else:
            logger.warning("Running on PRODUCTION - REAL MONEY at risk!")
        logger.info("=" * 60)

        return True

    def fetch_market_data(self, limit: int = 500) -> pd.DataFrame:
        """
        Fetch and prepare market data.

        Args:
            limit: Number of candles to fetch

        Returns:
            DataFrame with OHLCV data
        """
        klines = self.exchange.get_klines(
            symbol=Settings.SYMBOL,
            interval=Settings.TIMEFRAME,
            limit=limit
        )

        if not klines:
            logger.error("Failed to fetch market data")
            return None

        # Convert to DataFrame
        df = pd.DataFrame(klines, columns=[
            'time', 'open', 'high', 'low', 'close', 'volume',
            'close_time', 'quote_volume', 'trades',
            'taker_buy_base', 'taker_buy_quote', 'ignore'
        ])

        # Convert to numeric
        numeric_columns = ['open', 'high', 'low', 'close', 'volume']
        for col in numeric_columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

        # Convert timestamp
        df['time'] = pd.to_datetime(df['time'], unit='ms')

        logger.debug(f"Fetched {len(df)} candles")
        logger.debug(f"Latest close: {df['close'].iloc[-1]:.2f}")

        return df

    def check_entry_conditions(self, indicators_data: dict) -> bool:
        """
        Check if entry conditions are met.

        Long Entry: Zone changes TO GREEN (from non-GREEN)

        Args:
            indicators_data: Dict with all indicator values

        Returns:
            True if long entry conditions are met
        """
        zones = indicators_data['zone']
        current_zone = zones.iloc[-1]

        if self.previous_zone is None:
            logger.debug("Waiting for zone data...")
            return False

        if current_zone != 'GREEN':
            logger.debug(f"Entry skipped: Zone is {current_zone}, not GREEN")
            return False

        if self.previous_zone == 'GREEN':
            logger.debug("Entry skipped: Already in GREEN zone")
            return False

        logger.info(f"✓ Zone changed: {self.previous_zone} → {current_zone} (Entry signal!)")
        return True

    def check_exit_conditions(self, entry_price: float, current_zone: str) -> bool:
        """
        Check if exit conditions are met (zone changed FROM GREEN or stop loss).

        Args:
            entry_price: Entry price of the position
            current_zone: Current CDC zone

        Returns:
            True if should exit
        """
        if self.current_position != 'LONG':
            return False

        current_price = self.exchange.get_current_price(Settings.SYMBOL)

        # Check stop loss trigger
        stop_loss_price = entry_price * (1 - Settings.STOP_LOSS_PERCENT / 100)
        if current_price <= stop_loss_price:
            logger.warning(
                f"Stop Loss! Entry: {entry_price:.2f}, "
                f"Current: {current_price:.2f}, SL: {stop_loss_price:.2f}"
            )
            return True

        # Check zone change from GREEN
        if current_zone != 'GREEN':
            logger.info(f"Zone changed from GREEN to {current_zone}")
            return True

        return False

    def execute_trade(self, side: str, indicators_data: dict = None):
        """
        Execute a trade order.

        Args:
            side: 'BUY' or 'SELL'
            indicators_data: Current indicator data (for logging)
        """
        try:
            # Calculate position size (simplified - use fixed % of balance)
            balance = self.exchange.get_account_balance()
            usdt_balance = balance.get('USDT', 0)

            if side == 'BUY' and usdt_balance > 0:
                # Calculate quantity
                current_price = self.exchange.get_current_price(Settings.SYMBOL)
                position_value = usdt_balance * (Settings.POSITION_SIZE_PERCENT / 100)
                quantity = position_value / current_price

                # Log entry details
                zone = indicators_data['zone'] if indicators_data else 'N/A'

                logger.info(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] "
                          f"BUY Signal @ {current_price:.2f} | Zone: {zone}")

                logger.info(f"Buying {quantity:.4f} {Settings.SYMBOL} at {current_price:.2f}")
                order = self.exchange.place_order(Settings.SYMBOL, 'BUY', quantity)

                if order:
                    self.current_position = 'LONG'
                    self.entry_price = current_price
                    logger.info(f"✓ Position opened: {self.current_position} @ {self.entry_price:.2f}")

            elif side == 'SELL' and self.current_position == 'LONG':
                # Close position
                balance = self.exchange.get_account_balance()
                asset = Settings.SYMBOL.replace('USDT', '')
                asset_balance = balance.get(asset, 0)

                if asset_balance > 0:
                    current_price = self.exchange.get_current_price(Settings.SYMBOL)
                    pnl_percent = ((current_price - self.entry_price) / self.entry_price) * 100

                    logger.info(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] "
                              f"SELL Signal @ {current_price:.2f} | P&L: {pnl_percent:+.2f}%")

                    logger.info(f"Selling {asset_balance:.4f} {asset}")
                    order = self.exchange.place_order(Settings.SYMBOL, 'SELL', asset_balance)

                    if order:
                        logger.info(f"✓ Position closed. P&L: {pnl_percent:+.2f}%")
                        self.current_position = None
                        self.entry_price = None

        except Exception as e:
            logger.error(f"Error executing trade: {e}")

    def run(self):
        """Main bot loop."""
        if not self.initialize():
            logger.error("Failed to initialize bot")
            return

        logger.info("Bot started successfully. Press Ctrl+C to stop.")
        logger.info("")

        iteration = 0
        while self.running:
            try:
                iteration += 1
                logger.info(f"=== Iteration {iteration} ===")

                # Fetch market data
                df = self.fetch_market_data()

                if df is None:
                    logger.warning("No data available, waiting...")
                    time.sleep(Settings.SLEEP_SECONDS)
                    continue

                # Calculate all indicators
                indicators_data = Indicators.calculate_all(df)

                # Get current zone
                zones = indicators_data['zone']
                current_zone = zones.iloc[-1]

                # Log current state
                logger.info("-" * 60)
                logger.info(f"Zone: {current_zone} (Previous: {self.previous_zone})")
                logger.info(f"MACD: {indicators_data['macd']['macd'].iloc[-1]:.2f}, "
                          f"Signal: {indicators_data['macd']['signal'].iloc[-1]:.2f}, "
                          f"Hist: {indicators_data['macd']['histogram'].iloc[-1]:.2f}")
                logger.info(f"Golden Cross: {indicators_data['macd']['golden_cross']}, "
                          f"Death Cross: {indicators_data['macd']['death_cross']}")

                zigzag = indicators_data['zigzag']
                if zigzag['nearest_support']:
                    logger.info(f"Support: {zigzag['nearest_support']['price']:.2f} "
                              f"(near: {zigzag['price_near_support']})")
                if zigzag['nearest_resistance']:
                    logger.info(f"Resistance: {zigzag['nearest_resistance']['price']:.2f} "
                              f"(near: {zigzag['price_near_resistance']})")

                # Log current position status
                if self.current_position:
                    current_price = self.exchange.get_current_price(Settings.SYMBOL)
                    pnl_percent = ((current_price - self.entry_price) / self.entry_price) * 100
                    logger.info(f"Current Position: {self.current_position} | "
                              f"Entry: {self.entry_price:.2f} | "
                              f"P&L: {pnl_percent:+.2f}%")

                # Check for entry if no position
                if self.current_position is None:
                    if self.check_entry_conditions(indicators_data):
                        self.execute_trade('BUY', indicators_data)
                else:
                    # Check for exit if position exists
                    if self.check_exit_conditions(self.entry_price, current_zone):
                        self.execute_trade('SELL', indicators_data)

                # Update previous zone for next iteration
                self.previous_zone = current_zone

                # Sleep before next iteration
                logger.info(f"Sleeping {Settings.SLEEP_SECONDS} seconds...")
                logger.info("")
                time.sleep(Settings.SLEEP_SECONDS)

            except KeyboardInterrupt:
                logger.info("Interrupted by user")
                break
            except Exception as e:
                logger.error(f"Error in main loop: {e}")
                logger.info("Waiting before retry...")
                time.sleep(Settings.SLEEP_SECONDS)

        logger.info("Bot stopped.")


def main():
    """Run the trading bot."""
    bot = TradingBot()
    bot.run()


if __name__ == "__main__":
    main()
