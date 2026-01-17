import pandas as pd
import logging
from datetime import datetime
from config.settings import Settings
from src.exchange import BinanceAPI
from src.indicators import Indicators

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

    def fetch_historical_data(self, symbol: str, interval: str, limit: int = 1000) -> pd.DataFrame:
        """Fetch historical data for backtesting."""
        if not self.exchange.connect():
            logger.error("Failed to connect to exchange")
            return None

        klines = self.exchange.get_klines(symbol, interval, limit)

        if not klines:
            logger.error("Failed to fetch historical data")
            return None

        df = pd.DataFrame(klines, columns=[
            'time', 'open', 'high', 'low', 'close', 'volume',
            'close_time', 'quote_volume', 'trades',
            'taker_buy_base', 'taker_buy_quote', 'ignore'
        ])

        numeric_columns = ['open', 'high', 'low', 'close', 'volume']
        for col in numeric_columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

        df['time'] = pd.to_datetime(df['time'], unit='ms')

        logger.info(f"Fetched {len(df)} historical candles")
        return df

    def run_backtest(self, df: pd.DataFrame):
        """Run backtest on historical data."""
        logger.info("=" * 60)
        logger.info("BACKTESTING CDC ACTION ZONE STRATEGY")
        logger.info("=" * 60)
        logger.info(f"Data range: {df['time'].iloc[0]} to {df['time'].iloc[-1]}")
        logger.info(f"Total candles: {len(df)}")
        logger.info(f"Initial balance: ${self.initial_balance:.2f}")
        logger.info("=" * 60)

        # Start from enough candles for indicator calculation
        start_idx = 100

        for i in range(start_idx, len(df)):
            # Get data up to current candle
            current_df = df.iloc[:i+1].copy()

            # Calculate indicators
            indicators_data = Indicators.calculate_all(current_df)

            # Get current price
            current_price = current_df['close'].iloc[-1]
            zone = indicators_data['zone']
            macd = indicators_data['macd']
            zigzag = indicators_data['zigzag']

            # Check entry conditions
            if self.position is None:
                # Long entry conditions (AND gate)
                if (zone == 'GREEN' and
                    (macd['golden_cross'] or macd['histogram'].iloc[-1] > 0) and
                    zigzag['price_near_support']):

                    # Enter long
                    self.position = 'LONG'
                    self.entry_price = current_price
                    position_size = self.balance * 0.95  # Use 95% of balance
                    self.quantity = position_size / current_price

                    self.trades.append({
                        'type': 'BUY',
                        'price': current_price,
                        'time': current_df['time'].iloc[-1],
                        'quantity': self.quantity,
                        'balance': self.balance
                    })

                    logger.info(f"[{current_df['time'].iloc[-1]}] "
                              f"BUY @ {current_price:.2f} | Zone: {zone} | "
                              f"MACD Hist: {macd['histogram'].iloc[-1]:.2f}")

            else:
                # Check exit conditions (stop loss)
                stop_loss_price = self.entry_price * (1 - 2.0 / 100)  # 2% stop loss

                # Exit if stop loss hit
                if current_price <= stop_loss_price:
                    # Calculate P&L
                    pnl_percent = ((current_price - self.entry_price) / self.entry_price) * 100
                    pnl_amount = self.balance * (pnl_percent / 100)
                    self.balance += pnl_amount

                    self.trades.append({
                        'type': 'SELL',
                        'price': current_price,
                        'time': current_df['time'].iloc[-1],
                        'quantity': self.quantity,
                        'balance': self.balance,
                        'pnl_percent': pnl_percent
                    })

                    logger.info(f"[{current_df['time'].iloc[-1]}] "
                              f"SELL @ {current_price:.2f} | P&L: {pnl_percent:+.2f}% | "
                              f"Balance: ${self.balance:.2f}")

                    self.position = None
                    self.entry_price = None

        # Close any remaining position
        if self.position is not None:
            current_price = df['close'].iloc[-1]
            pnl_percent = ((current_price - self.entry_price) / self.entry_price) * 100
            pnl_amount = self.balance * (pnl_percent / 100)
            self.balance += pnl_amount

            self.trades.append({
                'type': 'SELL',
                'price': current_price,
                'time': df['time'].iloc[-1],
                'quantity': self.quantity,
                'balance': self.balance,
                'pnl_percent': pnl_percent
            })

            logger.info(f"[{df['time'].iloc[-1]}] "
                      f"Final SELL @ {current_price:.2f} | P&L: {pnl_percent:+.2f}%")

    def print_results(self):
        """Print backtest results."""
        logger.info("=" * 60)
        logger.info("BACKTEST RESULTS")
        logger.info("=" * 60)

        total_trades = len([t for t in self.trades if t['type'] == 'BUY'])
        winning_trades = len([t for t in self.trades if t.get('pnl_percent', 0) > 0])
        losing_trades = len([t for t in self.trades if t.get('pnl_percent', 0) < 0])

        final_balance = self.balance
        total_return = ((final_balance - self.initial_balance) / self.initial_balance) * 100

        logger.info(f"Total Trades: {total_trades}")
        logger.info(f"Winning Trades: {winning_trades}")
        logger.info(f"Losing Trades: {losing_trades}")

        if total_trades > 0:
            win_rate = (winning_trades / total_trades) * 100
            logger.info(f"Win Rate: {win_rate:.2f}%")

        logger.info(f"Initial Balance: ${self.initial_balance:.2f}")
        logger.info(f"Final Balance: ${final_balance:.2f}")
        logger.info(f"Total Return: {total_return:+.2f}%")
        logger.info("=" * 60)

        # Show individual trades
        if len(self.trades) > 0:
            logger.info("\nTrade History:")
            logger.info("-" * 60)
            for trade in self.trades:
                if trade['type'] == 'BUY':
                    logger.info(f"BUY  {trade['time']} | Price: ${trade['price']:.2f}")
                else:
                    logger.info(f"SELL {trade['time']} | Price: ${trade['price']:.2f} | "
                              f"P&L: {trade.get('pnl_percent', 0):+.2f}% | "
                              f"Balance: ${trade['balance']:.2f}")
        logger.info("=" * 60)


def main():
    """Run backtest."""
    backtester = Backtester()

    # Fetch historical data
    logger.info("Fetching historical data...")
    df = backtester.fetch_historical_data(
        symbol=Settings.SYMBOL,
        interval=Settings.TIMEFRAME,
        limit=1000
    )

    if df is None:
        logger.error("Failed to fetch data")
        return

    # Run backtest
    backtester.run_backtest(df)

    # Print results
    backtester.print_results()


if __name__ == "__main__":
    main()
