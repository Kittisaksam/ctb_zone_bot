"""Chart utility functions for backtest visualization."""

import os
from datetime import datetime

import matplotlib.pyplot as plt
import pandas as pd

# Zone colors
ZONE_COLORS = {
    'GREEN': '#2ecc71',
    'RED': '#e74c3c',
    'YELLOW': '#f1c40f',
    'BLUE': '#3498db'
}


def ensure_output_dir():
    """Ensure output/images directory exists."""
    os.makedirs('output/images', exist_ok=True)


def get_timestamp() -> str:
    """Get current timestamp for filenames.

    Returns:
        Timestamp string in YYYYMMDD_HHMMSS format
    """
    return datetime.now().strftime('%Y%m%d_%H%M%S')


def save_figure(fig, save_path: str = None, default_prefix: str = 'chart'):
    """Save figure to file.

    Args:
        fig: Matplotlib figure
        save_path: Full path to save file (optional)
        default_prefix: Default filename prefix if save_path not provided

    Returns:
        Path where file was saved
    """
    ensure_output_dir()
    if save_path is None:
        save_path = f'output/images/{default_prefix}_{get_timestamp()}.png'
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close(fig)
    return save_path


def setup_bar_style(ax, df, value_col: str, color_pos='#2ecc71', color_neg='#e74c3c'):
    """Setup bar chart with color-coded positive/negative values.

    Args:
        ax: Matplotlib axis
        df: DataFrame with data
        value_col: Column name for values
        color_pos: Color for positive values
        color_neg: Color for negative values
    """
    colors = [color_pos if x > 0 else color_neg for x in df[value_col]]
    ax.bar(df.index, df[value_col], color=colors, alpha=0.7, edgecolor='black')
    ax.axhline(y=0, color='black', linestyle='-', linewidth=1)
    ax.grid(True, alpha=0.3, axis='y')


def add_bar_labels(ax, bars, fmt: str = '{:.1f}'):
    """Add value labels on top of bars.

    Args:
        ax: Matplotlib axis
        bars: Bar container from ax.bar()
        fmt: Format string for labels
    """
    for bar in bars:
        height = bar.get_height()
        va = 'bottom' if height > 0 else 'top'
        ax.text(
            bar.get_x() + bar.get_width() / 2.,
            height,
            fmt.format(height),
            ha='center',
            va=va,
            fontsize=8,
            fontweight='bold'
        )
