"""Main entry point for the CDC Trading Bot.

This module re-exports the TradingBot from scripts/run_bot.py for convenience.
For new code, prefer importing directly from scripts.run_bot.
"""

import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.run_bot import TradingBot, main


if __name__ == "__main__":
    main()
