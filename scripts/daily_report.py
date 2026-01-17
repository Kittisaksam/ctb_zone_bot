#!/usr/bin/env python3
"""CDC Trading Bot - Daily Signal Report with Telegram Notification.

Check current CDC Action Zone signals for all symbols and send to Telegram.
Schedule this to run daily at 6 AM using cron or task scheduler.

Usage: python scripts/daily_report.py
"""

import logging
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import Settings
from src.telegram_utils import TelegramNotifier, format_signal_report, format_zone_change_alert
from src.signal_utils import get_multiple_signals
from src.utils import load_json_state, save_json_state

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Symbols to monitor
MONITORED_SYMBOLS = ['BTCUSDT', 'ETHUSDT', 'ADAUSDT', 'SOLUSDT', 'BNBUSDT', 'LAZIOUSDT']

# Zone state file
ZONE_STATE_FILE = 'data/zone_states.json'


def check_zone_changes(symbols: list, current_signals: list) -> list:
    """Check for zone changes compared to previous states.

    Args:
        symbols: List of symbol names
        current_signals: List of current signal dictionaries

    Returns:
        List of zone change dictionaries
    """
    previous_zones = load_json_state(ZONE_STATE_FILE)
    current_zones = {s['symbol']: s['zone'] for s in current_signals}
    zone_changes = []

    for symbol, current_zone in current_zones.items():
        if symbol not in previous_zones:
            logger.info(f"{symbol}: First time monitoring - Zone={current_zone}")
            continue

        old_zone = previous_zones[symbol]

        if current_zone == 'GREEN' and old_zone != 'GREEN':
            signal = next(s for s in current_signals if s['symbol'] == symbol)
            zone_changes.append({
                'symbol': symbol,
                'old_zone': old_zone,
                'new_zone': current_zone,
                'signal': signal,
                'type': 'BUY'
            })
            logger.info(f"🟢 {symbol}: {old_zone} → {current_zone} (BUY SIGNAL)")

        elif current_zone == 'RED' and old_zone != 'RED':
            signal = next(s for s in current_signals if s['symbol'] == symbol)
            zone_changes.append({
                'symbol': symbol,
                'old_zone': old_zone,
                'new_zone': current_zone,
                'signal': signal,
                'type': 'SELL'
            })
            logger.info(f"🔴 {symbol}: {old_zone} → {current_zone} (SELL SIGNAL)")

    # Save current zones for next time
    save_json_state(ZONE_STATE_FILE, current_zones)

    return zone_changes


def run_daily_report() -> bool:
    """Run daily signal check and send to Telegram.

    Returns:
        True if successful, False otherwise
    """
    logger.info("=" * 60)
    logger.info("CDC DAILY SIGNAL REPORT")
    logger.info("=" * 60)

    try:
        notifier = TelegramNotifier()
        logger.info("Telegram notifier initialized")

        logger.info(f"Checking signals for {len(MONITORED_SYMBOLS)} symbols...")
        signals = get_multiple_signals(MONITORED_SYMBOLS)

        if not signals:
            logger.error("No signals retrieved")
            return False

        # Check for zone changes and send immediate alerts
        logger.info("Checking for zone changes...")
        zone_changes = check_zone_changes(MONITORED_SYMBOLS, signals)

        if zone_changes:
            logger.info(f"Found {len(zone_changes)} zone change(s)")
            for change in zone_changes:
                alert_msg = format_zone_change_alert(
                    change['symbol'],
                    change['old_zone'],
                    change['new_zone'],
                    change['signal']['price'],
                    change['signal']['ema_fast'],
                    change['signal']['ema_slow']
                )
                if alert_msg:
                    notifier.send_message(alert_msg)

        # Format and send daily summary report
        message = format_signal_report(signals, Settings.TIMEFRAME)
        success = notifier.send_message(message)

        if success:
            logger.info("=" * 60)
            logger.info("✓ Daily report complete!")
            logger.info("Telegram notification sent")
            logger.info("=" * 60)
            return True

        logger.error("Failed to send Telegram notification")
        return False

    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        logger.error("Please set up Telegram credentials in .env file")
        return False
    except Exception as e:
        logger.error(f"Error running daily report: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main entry point."""
    success = run_daily_report()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
