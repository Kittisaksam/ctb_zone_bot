#!/usr/bin/env python3
"""CDC Trading Bot - Zone Change Alert.

Monitor CDC Action Zone changes and send immediate alerts to Telegram.
- Alert when zone changes TO GREEN (Buy signal)
- Alert when zone changes TO RED (Sell signal)

Usage: python scripts/zone_alert.py
"""

import logging
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import Settings
from src.telegram_utils import format_zone_change_alert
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


class ZoneChangeMonitor:
    """Monitor zone changes and send alerts."""

    def __init__(self, bot_token: str = None, chat_id: str = None):
        """Initialize monitor.

        Args:
            bot_token: Telegram bot token (defaults to env var)
            chat_id: Telegram chat ID (defaults to env var)
        """
        from src.telegram_utils import TelegramNotifier
        self.notifier = TelegramNotifier(bot_token, chat_id)

    def check_zone_changes(self, symbols: list) -> int:
        """Check for zone changes and send alerts.

        Args:
            symbols: List of trading pair symbols

        Returns:
            Number of alerts sent
        """
        previous_zones = load_json_state(ZONE_STATE_FILE)
        current_zones = {}
        alerts_sent = 0

        logger.info(f"Checking zone changes for {len(symbols)} symbols...")
        logger.info(f"Previous zones: {previous_zones}")

        signals = get_multiple_signals(symbols)

        for signal in signals:
            symbol = signal['symbol']
            current_zone = signal['zone']
            current_zones[symbol] = current_zone

            if symbol not in previous_zones:
                logger.info(f"{symbol}: First time monitoring - Zone={current_zone}")
                continue

            old_zone = previous_zones[symbol]

            if current_zone != old_zone:
                logger.info(f"{symbol}: Zone changed {old_zone} → {current_zone}")

                alert_msg = format_zone_change_alert(
                    symbol, old_zone, current_zone,
                    signal['price'], signal['ema_fast'], signal['ema_slow']
                )

                if alert_msg and self.notifier.send_message(alert_msg):
                    alerts_sent += 1
                    logger.info(f"✓ Alert sent for {symbol}")
                elif alert_msg:
                    logger.error(f"✗ Failed to send alert for {symbol}")

        # Save current zones for next time
        save_json_state(ZONE_STATE_FILE, current_zones)

        logger.info(f"Zone check complete. Alerts sent: {alerts_sent}")
        return alerts_sent


def main() -> int:
    """Main entry point.

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    logger.info("=" * 60)
    logger.info("CDC ZONE CHANGE ALERT")
    logger.info("=" * 60)

    try:
        monitor = ZoneChangeMonitor()
        alerts_sent = monitor.check_zone_changes(MONITORED_SYMBOLS)

        logger.info("=" * 60)
        if alerts_sent > 0:
            logger.info(f"✓ {alerts_sent} alert(s) sent!")
        else:
            logger.info("No zone changes detected")
        logger.info("=" * 60)
        return 0

    except Exception as e:
        logger.error(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
