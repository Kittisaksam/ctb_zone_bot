#!/usr/bin/env python3
"""
CDC Trading Bot - Backtest Mode

Run backtesting on historical data without requiring API keys.
Usage: python run_backtest.py
"""

import pandas as pd
import logging
import os
import sys
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import Settings
from src.exchange import BinanceAPI
from src.indicators import Indicators
from src.utils import convert_klines_to_dataframe, calculate_candles_per_year

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


class Backtester:
    """Backtesting engine for CDC trading strategy."""

    def __init__(self):
        self.exchange = BinanceAPI()
        self.trades = []
        self.initial_balance = 10000
        self.balance = self.initial_balance
        self.position = None
        self.entry_price = None
        self.previous_zone = None

    def fetch_historical_data(self, symbol: str, interval: str = None, limit: int = None) -> pd.DataFrame:
        """Fetch historical data for backtesting (public data, no API key needed).

        Args:
            symbol: Trading pair (e.g., 'BTCUSDT')
            interval: Timeframe (e.g., '1d', '1h', '15m')
            limit: Number of candles to fetch (auto-calculated from YEARS_BACK if None)

        Returns:
            DataFrame with OHLCV data or None if fetch fails
        """
        self.exchange.connect(public_only=True)

        if limit is None:
            interval = interval or Settings.TIMEFRAME
            candles_per_year = calculate_candles_per_year(interval)
            limit = min(Settings.YEARS_BACK * candles_per_year, 1000)
            logger.info(f"Fetching {Settings.YEARS_BACK} years of data ({limit} candles max)")

        klines = self.exchange.get_klines(symbol, interval, limit)

        if not klines:
            logger.error("Failed to fetch historical data")
            return None

        df = convert_klines_to_dataframe(klines)
        logger.info(f"Fetched {len(df)} historical candles")
        return df

    def run_backtest(self, df: pd.DataFrame):
        """Run backtest on historical data."""
        logger.info("=" * 60)
        logger.info("CDC ACTION ZONE STRATEGY - BACKTESTING")
        logger.info("=" * 60)
        logger.info(f"Symbol: {Settings.SYMBOL}")
        logger.info(f"Timeframe: {Settings.TIMEFRAME}")
        logger.info(f"Data range: {df['time'].iloc[0]} to {df['time'].iloc[-1]}")
        logger.info(f"Total candles: {len(df)}")
        logger.info(f"Initial balance: ${self.initial_balance:.2f}")
        logger.info(f"Stop Loss: {Settings.STOP_LOSS_PERCENT}%")
        logger.info("=" * 60)

        # Start from enough candles for indicator calculation
        start_idx = 100

        for i in range(start_idx, len(df)):
            # Get data up to current candle
            current_df = df.iloc[:i+1].copy()

            # Calculate indicators
            indicators_data = Indicators.calculate_all(current_df)

            # Get current price and zone
            current_price = current_df['close'].iloc[-1]
            zones = indicators_data['zone']  # Series of all zones
            current_zone = zones.iloc[-1]     # Current zone (last value)

            macd = indicators_data['macd']
            zigzag = indicators_data['zigzag']

            # Entry: zone changed TO GREEN
            if self.position is None:
                zone_changed_to_green = (
                    self.previous_zone is not None and
                    current_zone == 'GREEN' and
                    self.previous_zone != 'GREEN'
                )

                if zone_changed_to_green:
                    self._enter_long_position(current_df, current_price, current_zone)

            # Exit: zone changed FROM GREEN or stop loss hit
            elif self.position is not None:
                stop_loss_price = self.entry_price * (1 - Settings.STOP_LOSS_PERCENT / 100)
                should_exit = (current_zone != 'GREEN') or (current_price <= stop_loss_price)

                if should_exit:
                    self._exit_position(current_df, current_price, current_zone)

            # Update previous zone for next iteration
            self.previous_zone = current_zone

        # Close any remaining position at end of backtest
        if self.position is not None:
            self._exit_position(df, df['close'].iloc[-1], is_final=True)

    def _enter_long_position(self, df: pd.DataFrame, price: float, current_zone: str):
        """Enter a long position."""
        self.position = 'LONG'
        self.entry_price = price
        position_size = self.balance * 0.95
        self.quantity = position_size / price

        self.trades.append({
            'type': 'BUY',
            'price': price,
            'time': df['time'].iloc[-1],
            'quantity': self.quantity,
            'balance': self.balance
        })

        logger.info(
            f"[{df['time'].iloc[-1]}] "
            f"BUY @ {price:.2f} | Zone: {self.previous_zone} → {current_zone}"
        )

    def _exit_position(self, df: pd.DataFrame, price: float, current_zone: str = None, is_final: bool = False):
        """Exit a long position and calculate P&L."""
        pnl_percent = ((price - self.entry_price) / self.entry_price) * 100
        pnl_amount = self.balance * (pnl_percent / 100)
        self.balance += pnl_amount

        self.trades.append({
            'type': 'SELL',
            'price': price,
            'time': df['time'].iloc[-1],
            'quantity': self.quantity,
            'balance': self.balance,
            'pnl_percent': pnl_percent
        })

        if is_final:
            exit_reason = "Final"
        elif current_zone and current_zone != 'GREEN':
            exit_reason = "Zone changed"
        else:
            exit_reason = "Stop Loss"

        logger.info(
            f"[{df['time'].iloc[-1]}] "
            f"SELL @ {price:.2f} | P&L: {pnl_percent:+.2f}% | "
            f"Reason: {exit_reason} | Balance: ${self.balance:.2f}"
        )

        self.position = None
        self.entry_price = None

    def print_results(self):
        """Print backtest results."""
        results = self._calculate_results()

        logger.info("=" * 60)
        logger.info("BACKTEST RESULTS")
        logger.info("=" * 60)
        logger.info(f"Total Trades: {results['total_trades']}")
        logger.info(f"Winning Trades: {results['winning_trades']}")
        logger.info(f"Losing Trades: {results['losing_trades']}")

        if results['total_trades'] > 0:
            logger.info(f"Win Rate: {results['win_rate']:.2f}%")

        logger.info(f"Initial Balance: ${self.initial_balance:.2f}")
        logger.info(f"Final Balance: ${results['final_balance']:.2f}")
        logger.info(f"Total Return: {results['total_return']:+.2f}%")
        logger.info("=" * 60)

        self._print_trade_history()

    def _calculate_results(self) -> dict:
        """Calculate backtest results statistics."""
        total_trades = len([t for t in self.trades if t['type'] == 'BUY'])
        winning_trades = len([t for t in self.trades if t.get('pnl_percent', 0) > 0])
        losing_trades = len([t for t in self.trades if t.get('pnl_percent', 0) < 0])
        final_balance = self.balance
        total_return = ((final_balance - self.initial_balance) / self.initial_balance) * 100
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0

        return {
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'final_balance': final_balance,
            'total_return': total_return,
            'win_rate': win_rate
        }

    def _print_trade_history(self):
        """Print individual trade history."""
        if not self.trades:
            return

        logger.info("\nTrade History:")
        logger.info("-" * 90)

        for trade in self.trades:
            if trade['type'] == 'BUY':
                logger.info(
                    f"BUY  {trade['time']} | Price: ${trade['price']:.2f} | "
                    f"Qty: {trade['quantity']:.4f}"
                )
            else:
                logger.info(
                    f"SELL {trade['time']} | Price: ${trade['price']:.2f} | "
                    f"P&L: {trade.get('pnl_percent', 0):+6.2f}% | "
                    f"Balance: ${trade['balance']:10.2f}"
                )

        logger.info("=" * 60)

    def save_to_csv(self):
        """Save backtest results to CSV files."""
        # Create output directory if it doesn't exist
        os.makedirs('output', exist_ok=True)

        # Generate filename with timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        symbol = Settings.SYMBOL

        trades_csv = None

        # Save trades to CSV
        if len(self.trades) > 0:
            trades_df = pd.DataFrame(self.trades)
            trades_csv = f'output/{symbol}_trades_{timestamp}.csv'
            trades_df.to_csv(trades_csv, index=False)
            logger.info(f"Trades saved to: {trades_csv}")
        else:
            logger.info("No trades to save")

        # Save summary to CSV
        results = self._calculate_results()
        summary_data = {
            'Metric': [
                'Symbol', 'Timeframe', 'Initial Balance', 'Final Balance',
                'Total Return (%)', 'Total Trades', 'Winning Trades',
                'Losing Trades', 'Win Rate (%)', 'Stop Loss (%)', 'Timestamp'
            ],
            'Value': [
                symbol,
                Settings.TIMEFRAME,
                f"${self.initial_balance:.2f}",
                f"${results['final_balance']:.2f}",
                f"{results['total_return']:+.2f}",
                results['total_trades'],
                results['winning_trades'],
                results['losing_trades'],
                f"{results['win_rate']:.2f}",
                Settings.STOP_LOSS_PERCENT,
                datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            ]
        }

        summary_df = pd.DataFrame(summary_data)
        summary_csv = f'output/{symbol}_summary_{timestamp}.csv'
        summary_df.to_csv(summary_csv, index=False)
        logger.info(f"Summary saved to: {summary_csv}")

        return trades_csv, summary_csv


def main():
    """Run backtest."""
    logger.info("=" * 60)
    logger.info("CDC TRADING BOT - BACKTEST MODE")
    logger.info("=" * 60)
    logger.info("Initializing backtester...")
    logger.info("")

    backtester = Backtester()

    # Fetch historical data (using YEARS_BACK from settings)
    logger.info(f"Configuration: {Settings.SYMBOL} | {Settings.TIMEFRAME} | {Settings.YEARS_BACK} years")
    df = backtester.fetch_historical_data(
        symbol=Settings.SYMBOL,
        interval=Settings.TIMEFRAME
    )

    if df is None:
        logger.error("Failed to fetch data")
        return

    # Run backtest
    backtester.run_backtest(df)

    # Print results
    backtester.print_results()

    # Save to CSV
    logger.info("")
    logger.info("Saving results to CSV...")
    backtester.save_to_csv()


if __name__ == "__main__":
    main()
