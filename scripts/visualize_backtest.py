#!/usr/bin/env python3
"""
CDC Trading Bot - Backtest Visualization

Generate charts showing:
- Price with CDC Action Zone colors
- EMA 12 & EMA 26
- Buy/Sell signals
- MACD indicator

Usage: python visualize_backtest.py
"""

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import os
import sys
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import Settings
from src.exchange import BinanceAPI
from src.indicators import Indicators
from src.utils import convert_klines_to_dataframe

# Set Thai font for matplotlib
plt.rcParams['font.family'] = 'Arial Unicode MS'  # Mac
# plt.rcParams['font.family'] = 'SimHei'  # Windows

# Zone colors
ZONE_COLORS = {
    'GREEN': '#00FF00',
    'RED': '#FF0000',
    'YELLOW': '#FFFF00',
    'BLUE': '#0000FF'
}


def fetch_data(symbol: str, interval: str, limit: int = 500) -> pd.DataFrame:
    """Fetch historical data from Binance.

    Args:
        symbol: Trading pair (e.g., 'BTCUSDT')
        interval: Timeframe (e.g., '1d')
        limit: Number of candles to fetch

    Returns:
        DataFrame with OHLCV data
    """
    exchange = BinanceAPI()
    exchange.connect(public_only=True)
    klines = exchange.get_klines(symbol, interval, limit)
    return convert_klines_to_dataframe(klines)


def calculate_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate CDC zones, EMAs, and MACD indicators.

    Args:
        df: DataFrame with OHLCV data

    Returns:
        DataFrame with added indicator columns
    """
    ema_12 = Indicators.calculate_ema(df, 12)
    ema_26 = Indicators.calculate_ema(df, 26)
    zones = Indicators.cdc_action_zone(df)
    macd_data = Indicators.macd(df)

    df['ema_12'] = ema_12
    df['ema_26'] = ema_26
    df['zone'] = zones
    df['macd'] = macd_data['macd']
    df['macd_signal'] = macd_data['signal']
    df['macd_hist'] = macd_data['histogram']

    return df


def plot_cdc_action_zone(df: pd.DataFrame, symbol: str, save_path: str = None):
    """
    Plot CDC Action Zone chart similar to TradingView.

    Top panel: Price chart with zone backgrounds
    Bottom panel: MACD indicator
    """
    # Create figure with 2 subplots
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(16, 10),
                                     gridspec_kw={'height_ratios': [3, 1]})
    fig.suptitle(f'CDC Action Zone V3 - {symbol} ({Settings.TIMEFRAME})',
                 fontsize=16, fontweight='bold')

    # Calculate width for zone backgrounds
    total_bars = len(df)

    # Plot zone backgrounds (top panel)
    for i in range(total_bars):
        zone = df['zone'].iloc[i]
        color = ZONE_COLORS.get(zone, '#CCCCCC')

        # Add colored rectangle with transparency
        ax1.axvspan(i - 0.5, i + 0.5, alpha=0.15, color=color)

    # Plot candlesticks (simplified as line with high-low)
    ax1.plot(range(total_bars), df['close'], color='black', linewidth=1, label='Price')

    # Plot high-low range
    for i in range(total_bars):
        ax1.plot([i, i], [df['low'].iloc[i], df['high'].iloc[i]],
                color='black', linewidth=0.5, alpha=0.3)

    # Plot EMAs
    ax1.plot(range(total_bars), df['ema_12'], color='blue', linewidth=1.5,
             label='EMA 12 (Fast)', alpha=0.7)
    ax1.plot(range(total_bars), df['ema_26'], color='orange', linewidth=1.5,
             label='EMA 26 (Slow)', alpha=0.7)

    # Add buy/sell signals (zone changes)
    for i in range(100, total_bars):
        if i > 0:
            prev_zone = df['zone'].iloc[i - 1]
            curr_zone = df['zone'].iloc[i]

            # Buy signal: zone changed TO GREEN
            if curr_zone == 'GREEN' and prev_zone != 'GREEN':
                ax1.scatter(i, df['low'].iloc[i], marker='^',
                          color='green', s=100, zorder=5,
                          edgecolors='black', linewidths=1)
                ax1.text(i, df['low'].iloc[i] * 0.98, 'BUY',
                        fontsize=8, ha='center', color='green',
                        fontweight='bold')

            # Sell signal: zone changed FROM GREEN
            if prev_zone == 'GREEN' and curr_zone != 'GREEN':
                ax1.scatter(i, df['high'].iloc[i], marker='v',
                          color='red', s=100, zorder=5,
                          edgecolors='black', linewidths=1)
                ax1.text(i, df['high'].iloc[i] * 1.02, 'SELL',
                        fontsize=8, ha='center', color='red',
                        fontweight='bold')

    # Set x-axis with dates
    date_indices = range(0, total_bars, max(1, total_bars // 10))
    ax1.set_xticks(date_indices)
    ax1.set_xticklabels([df['time'].iloc[i].strftime('%Y-%m-%d')
                          for i in date_indices], rotation=45)

    ax1.set_ylabel('Price (USDT)', fontsize=11)
    ax1.set_title('Price & CDC Action Zone', fontsize=12)
    ax1.legend(loc='upper left', fontsize=9)
    ax1.grid(True, alpha=0.3)

    # Create legend for zones
    zone_patches = []
    for zone, color in ZONE_COLORS.items():
        patch = mpatches.Patch(color=color, alpha=0.3, label=zone)
        zone_patches.append(patch)
    ax1.legend(handles=zone_patches, loc='upper right', fontsize=9,
              title='CDC Zones')

    # Plot MACD (bottom panel)
    colors = ['green' if x > 0 else 'red' for x in df['macd_hist']]
    ax2.bar(range(total_bars), df['macd_hist'], color=colors, alpha=0.5,
           label='Histogram')

    ax2.plot(range(total_bars), df['macd'], color='blue', linewidth=1.5,
             label='MACD Line')
    ax2.plot(range(total_bars), df['macd_signal'], color='orange',
             linewidth=1.5, label='Signal Line')

    ax2.set_xticks(date_indices)
    ax2.set_xticklabels([df['time'].iloc[i].strftime('%Y-%m-%d')
                          for i in date_indices], rotation=45)

    ax2.set_ylabel('MACD', fontsize=11)
    ax2.set_xlabel('Date', fontsize=11)
    ax2.axhline(y=0, color='black', linestyle='--', linewidth=0.5)
    ax2.legend(loc='upper left', fontsize=9)
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()

    # Save or show
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Chart saved to: {save_path}")
    else:
        plt.show()

    plt.close()


def plot_equity_curve(trades_csv: str, save_path: str = None):
    """Plot equity curve from backtest results."""
    # Read trades
    df = pd.read_csv(trades_csv)

    # Filter only SELL trades (with P&L)
    sells = df[df['type'] == 'SELL'].copy()

    if len(sells) == 0:
        print("No trades to plot")
        return

    # Create figure
    fig, ax = plt.subplots(figsize=(14, 6))

    # Plot equity curve
    ax.plot(range(len(sells)), sells['balance'],
             marker='o', linewidth=2, markersize=4,
             color='green', label='Balance')

    # Mark winning and losing trades
    for idx, (_, row) in enumerate(sells.iterrows()):
        pnl = row.get('pnl_percent', 0)
        color = 'green' if pnl > 0 else 'red'
        marker = '^' if pnl > 0 else 'v'

        ax.scatter(idx, row['balance'], marker=marker,
                  color=color, s=80, zorder=5,
                  edgecolors='black', linewidths=0.5)

    # Initial balance line
    ax.axhline(y=10000, color='blue', linestyle='--',
              linewidth=1, label='Initial Balance')

    # Set x-axis
    ax.set_xticks(range(len(sells)))
    ax.set_xticklabels([pd.to_datetime(row['time']).strftime('%Y-%m-%d')
                        for _, row in sells.iterrows()], rotation=45)

    ax.set_xlabel('Trade Exit Date', fontsize=11)
    ax.set_ylabel('Balance (USDT)', fontsize=11)
    ax.set_title('Equity Curve - Backtest Results', fontsize=14, fontweight='bold')
    ax.legend(loc='upper left', fontsize=10)
    ax.grid(True, alpha=0.3)

    # Add stats text box
    total_return = ((sells['balance'].iloc[-1] - 10000) / 10000) * 100
    winning_trades = len(sells[sells['pnl_percent'] > 0])
    total_trades = len(sells)
    win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0

    stats_text = f"""Total Return: {total_return:+.2f}%
Win Rate: {win_rate:.2f}% ({winning_trades}/{total_trades})
Final Balance: ${sells['balance'].iloc[-1]:.2f}"""

    ax.text(0.02, 0.98, stats_text,
           transform=ax.transAxes,
           verticalalignment='top',
           bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5),
           fontsize=10)

    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Equity curve saved to: {save_path}")
    else:
        plt.show()

    plt.close()


def main():
    """Generate visualizations."""
    import os
    os.makedirs('output/images', exist_ok=True)
    os.makedirs('data', exist_ok=True)

    symbol = Settings.SYMBOL
    interval = Settings.TIMEFRAME

    print(f"Fetching data for {symbol} ({interval})...")
    df = fetch_data(symbol, interval, limit=1000)

    print("Calculating indicators...")
    df = calculate_indicators(df)

    # Save raw data with indicators
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    data_path = f'data/{symbol}_{interval}_{timestamp}.csv'
    df.to_csv(data_path, index=False)
    print(f"Raw data saved to: {data_path}")

    # Plot CDC Action Zone
    print("Generating CDC Action Zone chart...")
    chart_path = f'output/images/{symbol}_cdc_zone_{timestamp}.png'
    plot_cdc_action_zone(df, symbol, chart_path)

    # Plot equity curve if trades file exists
    import glob
    trades_files = glob.glob('output/*_trades_*.csv')
    if trades_files:
        latest_trades = max(trades_files, key=os.path.getctime)
        print(f"Generating equity curve from {latest_trades}...")
        equity_path = f'output/images/{symbol}_equity_{timestamp}.png'
        plot_equity_curve(latest_trades, equity_path)

    print("\n✓ Visualization complete!")
    print(f"Charts saved to output/images/")
    print(f"Raw data saved to data/")


if __name__ == "__main__":
    main()
