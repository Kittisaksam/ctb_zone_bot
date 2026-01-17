#!/usr/bin/env python3
"""
CDC Trading Bot - Multi-Symbol Backtest

Run backtests on multiple cryptocurrency pairs simultaneously.
Usage: python scripts/run_multi_backtest.py

Example symbols: BTCUSDT, ETHUSDT, ADAUSDT, SOLUSDT, LAZIOUSDT, BNBUSDT
"""

import pandas as pd
import logging
import sys
import os
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import Settings
from src.indicators import Indicators
from src.utils import convert_klines_to_dataframe, calculate_candles_per_year
from scripts.run_backtest import Backtester

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


class MultiSymbolBacktester:
    """Run backtests on multiple symbols."""

    def __init__(self, symbols: list):
        """
        Initialize with list of symbols.

        Args:
            symbols: List of trading pairs (e.g., ['BTCUSDT', 'ETHUSDT'])
        """
        self.symbols = symbols
        self.results = {}

    def save_raw_data(self, df: pd.DataFrame, symbol: str):
        """Save raw data with indicators to CSV.

        Args:
            df: DataFrame with OHLCV data
            symbol: Trading pair symbol
        """
        os.makedirs('data', exist_ok=True)

        indicators_data = Indicators.calculate_all(df)

        df_copy = df.copy()
        df_copy['ema_12'] = Indicators.calculate_ema(df, 12)
        df_copy['ema_26'] = Indicators.calculate_ema(df, 26)
        df_copy['zone'] = indicators_data['zone']
        df_copy['macd'] = indicators_data['macd']['macd'].values
        df_copy['macd_signal'] = indicators_data['macd']['signal'].values
        df_copy['macd_hist'] = indicators_data['macd']['histogram'].values

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'data/{symbol}_{Settings.TIMEFRAME}_{timestamp}.csv'

        df_copy.to_csv(filename, index=False)
        logger.info(f"Raw data saved: {filename} ({len(df_copy)} rows with indicators)")

    def run_backtest_symbol(self, symbol: str) -> dict:
        """
        Run backtest for a single symbol.

        Args:
            symbol: Trading pair (e.g., 'BTCUSDT')

        Returns:
            Dict with backtest results or None if failed
        """
        logger.info(f"{'='*60}")
        logger.info(f"BACKTESTING {symbol}")
        logger.info(f"{'='*60}")

        original_symbol = Settings.SYMBOL
        Settings.SYMBOL = symbol

        try:
            backtester = Backtester()

            logger.info(f"Fetching historical data for {symbol} ({Settings.TIMEFRAME})...")
            df = backtester.fetch_historical_data(symbol=symbol, interval=Settings.TIMEFRAME)

            if df is None:
                logger.error(f"Failed to fetch data for {symbol}")
                return None

            self.save_raw_data(df, symbol)
            backtester.run_backtest(df)

            result = self._compile_backtest_results(backtester, symbol)
            self._log_symbol_summary(result)

            return result

        except Exception as e:
            logger.error(f"Error backtesting {symbol}: {e}")
            import traceback
            traceback.print_exc()
            return None

        finally:
            Settings.SYMBOL = original_symbol

    def _compile_backtest_results(self, backtester: 'Backtester', symbol: str) -> dict:
        """Compile backtest results into a dictionary."""
        trades = backtester.trades
        total_trades = len([t for t in trades if t['type'] == 'BUY'])
        winning_trades = len([t for t in trades if t.get('pnl_percent', 0) > 0])
        losing_trades = len([t for t in trades if t.get('pnl_percent', 0) < 0])
        final_balance = backtester.balance
        total_return = ((final_balance - backtester.initial_balance) / backtester.initial_balance) * 100
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0

        return {
            'symbol': symbol,
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': win_rate,
            'initial_balance': backtester.initial_balance,
            'final_balance': final_balance,
            'total_return': total_return,
            'trades': trades
        }

    def _log_symbol_summary(self, result: dict):
        """Log summary for a single symbol backtest."""
        logger.info(f"{'='*60}")
        logger.info(f"SUMMARY - {result['symbol']}")
        logger.info(f"{'='*60}")
        logger.info(f"Total Trades: {result['total_trades']}")
        logger.info(f"Win Rate: {result['win_rate']:.2f}%")
        logger.info(f"Total Return: {result['total_return']:+.2f}%")
        logger.info(f"Final Balance: ${result['final_balance']:.2f}")
        logger.info(f"{'='*60}")
        logger.info("")

    def run_all(self):
        """Run backtests for all symbols."""
        logger.info("="*60)
        logger.info("MULTI-SYMBOL BACKTEST")
        logger.info("="*60)
        logger.info(f"Symbols: {', '.join(self.symbols)}")
        logger.info(f"Timeframe: {Settings.TIMEFRAME}")
        logger.info(f"Years Back: {Settings.YEARS_BACK}")
        logger.info("="*60)
        logger.info("")

        results_list = []

        for symbol in self.symbols:
            result = self.run_backtest_symbol(symbol)
            if result:
                results_list.append(result)
                self.results[symbol] = result

        # Generate comparison report
        self.generate_comparison_report(results_list)

        # Save all results to CSV
        self.save_all_results(results_list)

    def generate_comparison_report(self, results: list):
        """Generate comparison report for all symbols."""
        if not results:
            logger.warning("No results to compare")
            return

        logger.info("")
        logger.info("="*80)
        logger.info("MULTI-SYMBOL COMPARISON REPORT")
        logger.info("="*80)

        # Create comparison DataFrame
        df_results = pd.DataFrame(results)

        # Sort by total return
        df_results = df_results.sort_values('total_return', ascending=False)

        # Display table
        print("\n" + "="*80)
        print(f"{'Symbol':<12} {'Trades':<8} {'Win Rate':<10} {'Total Return':<13} {'Final Balance':<15}")
        print("="*80)

        for _, row in df_results.iterrows():
            return_color = '🟢' if row['total_return'] > 0 else '🔴'
            print(f"{row['symbol']:<12} {row['total_trades']:<8} "
                  f"{row['win_rate']:>6.2f}% {' ':<3} "
                  f"{return_color} {row['total_return']:>+6.2f}% {' ':<3} "
                  f"${row['final_balance']:>10.2f}")

        print("="*80)

        # Statistics
        avg_return = df_results['total_return'].mean()
        avg_win_rate = df_results['win_rate'].mean()
        profitable_symbols = len(df_results[df_results['total_return'] > 0])

        print(f"\nAverage Return: {avg_return:+.2f}%")
        print(f"Average Win Rate: {avg_win_rate:.2f}%")
        print(f"Profitable Symbols: {profitable_symbols}/{len(df_results)}")
        print("="*80)
        logger.info("")

    def save_all_results(self, results: list):
        """Save all results to CSV files."""
        import os
        os.makedirs('output', exist_ok=True)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        # Save comparison summary
        df_results = pd.DataFrame(results)
        df_results = df_results.sort_values('total_return', ascending=False)

        summary_csv = f'output/multi_symbol_summary_{timestamp}.csv'
        df_results[['symbol', 'total_trades', 'winning_trades', 'losing_trades',
                     'win_rate', 'initial_balance', 'final_balance', 'total_return']].to_csv(
            summary_csv, index=False)
        logger.info(f"Multi-symbol summary saved to: {summary_csv}")

        # Save individual trades for each symbol
        for result in results:
            if result['trades']:
                df_trades = pd.DataFrame(result['trades'])
                trades_csv = f"output/{result['symbol']}_trades_{timestamp}.csv"
                df_trades.to_csv(trades_csv, index=False)
                logger.info(f"Trades saved for {result['symbol']}: {trades_csv}")


def main():
    """Run multi-symbol backtest."""
    # Default symbols to test
    DEFAULT_SYMBOLS = [
        'BTCUSDT',  # Bitcoin
        'ETHUSDT',  # Ethereum
        'ADAUSDT',  # Cardano
        'SOLUSDT',  # Solana
        'BNBUSDT',  # Binance Coin
        'LAZIOUSDT' # Lazio (fan token)
    ]

    logger.info("="*60)
    logger.info("CDC TRADING BOT - MULTI-SYMBOL BACKTEST")
    logger.info("="*60)
    logger.info(f"Symbols: {', '.join(DEFAULT_SYMBOLS)}")
    logger.info(f"Timeframe: {Settings.TIMEFRAME}")
    logger.info(f"Years Back: {Settings.YEARS_BACK}")
    logger.info("="*60)
    logger.info("")

    # Create and run multi-symbol backtester
    backtester = MultiSymbolBacktester(DEFAULT_SYMBOLS)
    backtester.run_all()

    logger.info("")
    logger.info("✓ Multi-symbol backtest complete!")
    logger.info("Results saved to output/ directory")


if __name__ == "__main__":
    main()
