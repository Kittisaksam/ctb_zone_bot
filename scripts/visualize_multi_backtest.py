#!/usr/bin/env python3
"""
CDC Trading Bot - Multi-Symbol Backtest Visualizer

Generate comparison charts for multi-symbol backtest results.
Usage: python scripts/visualize_multi_backtest.py
"""

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import os
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MultiBacktestVisualizer:
    """Create visualizations for multi-symbol backtest results."""

    def __init__(self, summary_file: str = None):
        """
        Initialize with summary file path.

        Args:
            summary_file: Path to multi_symbol_summary CSV file
        """
        if summary_file is None:
            # Find most recent summary file
            output_files = [f for f in os.listdir('output') if 'multi_symbol_summary' in f]
            if not output_files:
                raise FileNotFoundError("No multi-symbol summary files found in output/")
            summary_file = f"output/{sorted(output_files)[-1]}"

        self.summary_file = summary_file
        self.df_summary = pd.read_csv(summary_file)
        logger.info(f"Loaded summary: {summary_file}")
        logger.info(f"Symbols: {', '.join(self.df_summary['symbol'].tolist())}")

    def plot_comparison_bar_chart(self, save_path: str = None):
        """
        Create comparison bar chart for all symbols.

        Args:
            save_path: Path to save the chart (default: output/multi_comparison.png)

        Returns:
            DataFrame with summary data
        """
        df = self.df_summary.sort_values('total_return', ascending=False)

        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        fig.suptitle('Multi-Symbol Backtest Comparison', fontsize=16, fontweight='bold')

        colors = ['#2ecc71' if x > 0 else '#e74c3c' for x in df['total_return']]

        # 1. Total Return
        ax1 = axes[0, 0]
        bars1 = ax1.bar(df['symbol'], df['total_return'], color=colors, alpha=0.7, edgecolor='black')
        ax1.set_title('Total Return (%)', fontweight='bold')
        ax1.set_ylabel('Return %')
        ax1.axhline(y=0, color='black', linestyle='--', linewidth=0.8)
        ax1.tick_params(axis='x', rotation=45)
        for bar, val in zip(bars1, df['total_return']):
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2., height,
                    f'{val:+.1f}%', ha='center', va='bottom' if height > 0 else 'top',
                    fontsize=8, fontweight='bold')

        # 2. Win Rate
        ax2 = axes[0, 1]
        bars2 = ax2.bar(df['symbol'], df['win_rate'], color='#3498db', alpha=0.7, edgecolor='black')
        ax2.set_title('Win Rate (%)', fontweight='bold')
        ax2.set_ylabel('Win Rate %')
        ax2.axhline(y=50, color='orange', linestyle='--', linewidth=1, label='50%')
        ax2.tick_params(axis='x', rotation=45)
        ax2.legend()
        for bar, val in zip(bars2, df['win_rate']):
            height = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width()/2., height,
                    f'{val:.1f}%', ha='center', va='bottom', fontsize=8)

        # 3. Total Trades
        ax3 = axes[1, 0]
        bars3 = ax3.bar(df['symbol'], df['total_trades'], color='#9b59b6', alpha=0.7, edgecolor='black')
        ax3.set_title('Total Trades', fontweight='bold')
        ax3.set_ylabel('Number of Trades')
        ax3.tick_params(axis='x', rotation=45)
        for bar, val in zip(bars3, df['total_trades']):
            height = bar.get_height()
            ax3.text(bar.get_x() + bar.get_width()/2., height,
                    f'{int(val)}', ha='center', va='bottom', fontsize=9)

        # 4. Final Balance
        ax4 = axes[1, 1]
        bars4 = ax4.bar(df['symbol'], df['final_balance'], color='#f39c12', alpha=0.7, edgecolor='black')
        ax4.set_title('Final Balance (USD)', fontweight='bold')
        ax4.set_ylabel('Balance ($)')
        ax4.axhline(y=10000, color='green', linestyle='--', linewidth=1, label='Initial')
        ax4.tick_params(axis='x', rotation=45)
        ax4.legend()
        for bar, val in zip(bars4, df['final_balance']):
            height = bar.get_height()
            ax4.text(bar.get_x() + bar.get_width()/2., height,
                    f'${val:,.0f}', ha='center', va='bottom', fontsize=8)

        plt.tight_layout()

        if save_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            save_path = f'output/images/multi_comparison_{timestamp}.png'

        os.makedirs('output/images', exist_ok=True)
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        logger.info(f"Comparison chart saved: {save_path}")
        plt.close()

        return df

    def plot_ranking_table(self, save_path: str = None):
        """
        Create ranking table visualization.

        Args:
            save_path: Path to save the chart (default: output/multi_ranking.png)

        Returns:
            DataFrame with rankings
        """
        df = self.df_summary.copy()
        df['rank'] = df['total_return'].rank(ascending=False)
        df = df.sort_values('rank')

        fig, ax = plt.subplots(figsize=(12, 6))
        ax.axis('tight')
        ax.axis('off')

        # Format data for table
        table_data = []
        for _, row in df.iterrows():
            table_data.append([
                int(row['rank']),
                row['symbol'],
                int(row['total_trades']),
                f"{row['win_rate']:.1f}%",
                f"${row['final_balance']:,.2f}",
                f"{row['total_return']:+.2f}%"
            ])

        columns = ['Rank', 'Symbol', 'Trades', 'Win Rate', 'Final Balance', 'Total Return']

        # Color cells based on return
        cell_colors = []
        for _, row in df.iterrows():
            row_colors = ['lightgray'] * 6
            if row['total_return'] > 0:
                row_colors[5] = '#d4edda'  # Light green
            else:
                row_colors[5] = '#f8d7da'  # Light red
            # Highlight top 3
            if row['rank'] == 1:
                row_colors[0] = '#ffd700'  # Gold
            elif row['rank'] == 2:
                row_colors[0] = '#c0c0c0'  # Silver
            elif row['rank'] == 3:
                row_colors[0] = '#cd7f32'  # Bronze
            cell_colors.append(row_colors)

        table = ax.table(cellText=table_data, colLabels=columns, cellLoc='center',
                        cellColours=cell_colors, colWidths=[0.1, 0.2, 0.15, 0.15, 0.2, 0.2])

        table.auto_set_font_size(False)
        table.set_fontsize(10)
        table.scale(1, 2)

        # Style header
        for i in range(len(columns)):
            table[(0, i)].set_facecolor('#34495e')
            table[(0, i)].set_text_props(weight='bold', color='white')

        plt.title('Multi-Symbol Backtest Ranking', fontsize=14, fontweight='bold', pad=20)

        if save_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            save_path = f'output/images/multi_ranking_{timestamp}.png'

        os.makedirs('output/images', exist_ok=True)
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        logger.info(f"Ranking table saved: {save_path}")
        plt.close()

        return df

    def plot_pnl_distribution(self, save_path: str = None):
        """
        Create P&L distribution chart using trade data.

        Args:
            save_path: Path to save the chart (default: output/multi_pnl_dist.png)

        Returns:
            DataFrame with trade statistics
        """
        output_files = [f for f in os.listdir('output') if '_trades_' in f]

        if not output_files:
            logger.warning("No trade files found")
            return None

        fig, axes = plt.subplots(2, 3, figsize=(16, 10))
        fig.suptitle('P&L Distribution by Symbol', fontsize=16, fontweight='bold')

        symbols = [s.replace('USDT', '') for s in self.df_summary['symbol'].unique()]
        axes_flat = axes.flatten()

        for idx, symbol in enumerate(symbols):
            if idx >= len(axes_flat):
                break

            # Find trade file for this symbol
            trade_files = [f for f in output_files if symbol in f]
            if not trade_files:
                continue

            latest_trade_file = f"output/{sorted(trade_files)[-1]}"
            df_trades = pd.read_csv(latest_trade_file)

            # Filter only SELL trades with P&L
            sells = df_trades[df_trades['type'] == 'SELL']['pnl_percent'].dropna()

            ax = axes_flat[idx]

            # Create histogram with separate colors for positive/negative
            bins = 10
            positive_pnl = sells[sells > 0]
            negative_pnl = sells[sells < 0]

            ax.hist(positive_pnl, bins=bins, color='#2ecc71', alpha=0.7, edgecolor='black', label='Profit')
            ax.hist(negative_pnl, bins=bins, color='#e74c3c', alpha=0.7, edgecolor='black', label='Loss')
            ax.axvline(x=0, color='black', linestyle='--', linewidth=1)
            ax.set_title(f'{symbol}USDT', fontweight='bold')
            ax.set_xlabel('P&L (%)')
            ax.set_ylabel('Frequency')
            ax.grid(True, alpha=0.3)

            # Add stats text
            avg_pnl = sells.mean()
            win_rate = (sells > 0).sum() / len(sells) * 100
            stats_text = f'Avg: {avg_pnl:+.2f}%\nWin Rate: {win_rate:.1f}%'
            ax.text(0.95, 0.95, stats_text, transform=ax.transAxes,
                   fontsize=9, verticalalignment='top',
                   horizontalalignment='right',
                   bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

        # Hide unused subplots
        for idx in range(len(symbols), len(axes_flat)):
            axes_flat[idx].axis('off')

        plt.tight_layout()

        if save_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            save_path = f'output/images/multi_pnl_dist_{timestamp}.png'

        os.makedirs('output/images', exist_ok=True)
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        logger.info(f"P&L distribution chart saved: {save_path}")
        plt.close()

        return self.df_summary

    def plot_individual_symbols(self, save_path: str = None):
        """
        Create individual charts for each symbol.

        Args:
            save_path: Base path for charts (default: output/images/individual_<symbol>_<timestamp>.png)

        Returns:
            List of created file paths
        """
        output_files = [f for f in os.listdir('output') if '_trades_' in f]
        if not output_files:
            logger.warning("No trade files found")
            return []

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        created_files = []

        for symbol_full in self.df_summary['symbol'].unique():
            symbol = symbol_full.replace('USDT', '')

            # Find trade file for this symbol
            trade_files = [f for f in output_files if symbol in f]
            if not trade_files:
                continue

            latest_trade_file = f"output/{sorted(trade_files)[-1]}"
            df_trades = pd.read_csv(latest_trade_file)

            # Create figure
            fig, axes = plt.subplots(2, 2, figsize=(14, 10))
            fig.suptitle(f'{symbol_full} Backtest Analysis', fontsize=16, fontweight='bold')

            # Filter SELL trades with P&L
            sells = df_trades[df_trades['type'] == 'SELL'].copy()

            if len(sells) == 0:
                plt.close()
                continue

            # 1. Equity Curve
            ax1 = axes[0, 0]
            ax1.plot(range(len(sells)), sells['balance'],
                    marker='o', linewidth=2, markersize=4,
                    color='green', label='Balance')
            ax1.axhline(y=10000, color='blue', linestyle='--', linewidth=1, label='Initial')

            for idx, (_, row) in enumerate(sells.iterrows()):
                pnl = row.get('pnl_percent', 0)
                color = 'green' if pnl > 0 else 'red'
                marker = '^' if pnl > 0 else 'v'
                ax1.scatter(idx, row['balance'], marker=marker,
                          color=color, s=80, zorder=5, edgecolors='black', linewidths=0.5)

            ax1.set_title('Equity Curve', fontweight='bold')
            ax1.set_ylabel('Balance ($)')
            ax1.legend(loc='upper left', fontsize=8)
            ax1.grid(True, alpha=0.3)

            # 2. P&L Distribution
            ax2 = axes[0, 1]
            positive_pnl = sells[sells['pnl_percent'] > 0]['pnl_percent']
            negative_pnl = sells[sells['pnl_percent'] < 0]['pnl_percent']

            ax2.hist(positive_pnl, bins=10, color='#2ecc71', alpha=0.7, edgecolor='black', label='Profit')
            ax2.hist(negative_pnl, bins=10, color='#e74c3c', alpha=0.7, edgecolor='black', label='Loss')
            ax2.axvline(x=0, color='black', linestyle='--', linewidth=1)
            ax2.set_title('P&L Distribution', fontweight='bold')
            ax2.set_xlabel('P&L (%)')
            ax2.set_ylabel('Frequency')
            ax2.legend()
            ax2.grid(True, alpha=0.3)

            # 3. Trade Results Timeline
            ax3 = axes[1, 0]
            colors = ['#2ecc71' if x > 0 else '#e74c3c' for x in sells['pnl_percent']]
            ax3.bar(range(len(sells)), sells['pnl_percent'], color=colors, alpha=0.7, edgecolor='black')
            ax3.axhline(y=0, color='black', linestyle='-', linewidth=1)
            ax3.set_title('Trade Results', fontweight='bold')
            ax3.set_ylabel('P&L (%)')
            ax3.set_xlabel('Trade #')
            ax3.grid(True, alpha=0.3, axis='y')

            # 4. Statistics Summary
            ax4 = axes[1, 1]
            ax4.axis('off')

            total_return = ((sells['balance'].iloc[-1] - 10000) / 10000) * 100
            winning_trades = len(sells[sells['pnl_percent'] > 0])
            total_trades = len(sells)
            win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
            avg_win = positive_pnl.mean() if len(positive_pnl) > 0 else 0
            avg_loss = negative_pnl.mean() if len(negative_pnl) > 0 else 0
            max_drawdown = ((sells['balance'].min() - sells['balance'].max()) / sells['balance'].max()) * 100

            stats_text = f"""
            STATISTICS SUMMARY

            Total Trades: {total_trades}
            Winning Trades: {winning_trades}
            Losing Trades: {total_trades - winning_trades}

            Win Rate: {win_rate:.2f}%
            Total Return: {total_return:+.2f}%

            Avg Win: {avg_win:+.2f}%
            Avg Loss: {avg_loss:+.2f}%

            Final Balance: ${sells['balance'].iloc[-1]:,.2f}
            Max Drawdown: {max_drawdown:.2f}%
            """

            # Color code return
            return_color = 'green' if total_return > 0 else 'red'

            ax4.text(0.1, 0.5, stats_text, transform=ax4.transAxes,
                    fontsize=10, verticalalignment='center',
                    bbox=dict(boxstyle='round', facecolor='lightgray', alpha=0.8),
                    family='monospace')

            plt.tight_layout()

            if save_path is None:
                chart_path = f'output/images/individual_{symbol}_{timestamp}.png'
            else:
                chart_path = f'{save_path}/individual_{symbol}_{timestamp}.png'

            os.makedirs('output/images', exist_ok=True)
            plt.savefig(chart_path, dpi=150, bbox_inches='tight')
            logger.info(f"Individual chart saved: {chart_path}")
            plt.close()

            created_files.append(chart_path)

        return created_files


def main():
    """Generate all multi-symbol visualizations."""
    logger.info("="*60)
    logger.info("MULTI-SYMBOL BACKTEST VISUALIZER")
    logger.info("="*60)

    try:
        visualizer = MultiBacktestVisualizer()

        # Generate all visualizations
        logger.info("\nGenerating comparison bar chart...")
        visualizer.plot_comparison_bar_chart()

        logger.info("\nGenerating ranking table...")
        visualizer.plot_ranking_table()

        logger.info("\nGenerating P&L distribution...")
        visualizer.plot_pnl_distribution()

        logger.info("\nGenerating individual symbol charts...")
        visualizer.plot_individual_symbols()

        logger.info("\n" + "="*60)
        logger.info("✓ All visualizations complete!")
        logger.info("Charts saved to output/images/ directory")
        logger.info("="*60)

    except FileNotFoundError as e:
        logger.error(f"Error: {e}")
        logger.error("Please run multi-symbol backtest first:")
        logger.error("  python scripts/run_multi_backtest.py")
    except Exception as e:
        logger.error(f"Error: {e}")


if __name__ == "__main__":
    main()
