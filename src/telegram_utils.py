"""Telegram notification utilities for the CDC Trading Bot."""

import logging
import os
from datetime import datetime
from typing import Optional

import requests

logger = logging.getLogger(__name__)


class TelegramNotifier:
    """Send notifications to Telegram."""

    def __init__(self, bot_token: Optional[str] = None, chat_id: Optional[str] = None):
        """Initialize Telegram notifier.

        Args:
            bot_token: Telegram bot token (from @BotFather)
            chat_id: Telegram chat ID to send messages to

        Raises:
            ValueError: If credentials are not configured
        """
        self.bot_token = bot_token or os.getenv('TELEGRAM_BOT_TOKEN')
        self.chat_id = chat_id or os.getenv('TELEGRAM_CHAT_ID')

        if not self.bot_token or not self.chat_id:
            raise ValueError(
                "TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID must be set in .env file.\n"
                "Get bot token from @BotFather\n"
                "Get chat_id from @userinfobot"
            )

        self.api_url = f"https://api.telegram.org/bot{self.bot_token}"

    def send_message(self, message: str) -> bool:
        """Send text message to Telegram.

        Args:
            message: Text message to send

        Returns:
            True if successful, False otherwise
        """
        try:
            response = requests.post(
                f"{self.api_url}/sendMessage",
                json={'chat_id': self.chat_id, 'text': message, 'parse_mode': 'Markdown'},
                timeout=10
            )
            response.raise_for_status()
            logger.info("Telegram message sent successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to send Telegram message: {e}")
            return False


def format_zone_change_alert(symbol: str, old_zone: str, new_zone: str,
                             price: float, ema_fast: float, ema_slow: float) -> Optional[str]:
    """Format zone change alert message.

    Args:
        symbol: Trading pair symbol
        old_zone: Previous zone
        new_zone: Current zone
        price: Current price
        ema_fast: Fast EMA value
        ema_slow: Slow EMA value

    Returns:
        Formatted alert message or None if not a significant change
    """
    from src.utils import get_signal_strength

    symbol_clean = symbol.replace('USDT', '')
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    if new_zone == 'GREEN' and old_zone != 'GREEN':
        message = (
            f"🟢 *BUY SIGNAL* - 🚀 {symbol_clean}\n\n"
            f"⏰ `{timestamp}`\n"
            f"💰 Price: `${price:,.2f}`\n"
            f"📈 Zone: `{old_zone}` → `{new_zone}`\n"
            f"📊 EMA 12: `{ema_fast:,.2f}`\n"
            f"📊 EMA 26: `{ema_slow:,.2f}`\n"
            f"\n🎯 *Action: ENTER LONG*\n"
            f"💪 Strength: {get_signal_strength(old_zone, new_zone)}\n"
            f"\n⚠️ *Do your own research before trading*"
        )
        return message

    if new_zone == 'RED' and old_zone != 'RED':
        message = (
            f"🔴 *SELL SIGNAL* - 🔻 {symbol_clean}\n\n"
            f"⏰ `{timestamp}`\n"
            f"💰 Price: `${price:,.2f}`\n"
            f"📉 Zone: `{old_zone}` → `{new_zone}`\n"
            f"📊 EMA 12: `{ema_fast:,.2f}`\n"
            f"📊 EMA 26: `{ema_slow:,.2f}`\n"
            f"\n🎯 *Action: EXIT LONG / SHORT*\n"
            f"⚠️ Strength: {get_signal_strength(old_zone, new_zone)}\n"
            f"\n⚠️ *Do your own research before trading*"
        )
        return message

    return None


def format_signal_report(signals: list, timeframe: str = '1d') -> str:
    """Format current signals into Telegram message.

    Args:
        signals: List of signal dictionaries with symbol, zone, price, ema_fast, ema_slow
        timeframe: Timeframe for the report

    Returns:
        Formatted message string
    """
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    message = f"📊 *CDC Daily Signal Report*\n`{timeframe} Timeframe`\n`{timestamp}`\n\n"

    # Classify by zone
    green_signals = [s for s in signals if s['zone'] == 'GREEN']
    red_signals = [s for s in signals if s['zone'] == 'RED']
    yellow_signals = [s for s in signals if s['zone'] == 'YELLOW']
    blue_signals = [s for s in signals if s['zone'] == 'BLUE']

    # Buy Zone (GREEN)
    if green_signals:
        message += "*🟢 BUY ZONE (Bullish)*\n"
        for s in green_signals:
            symbol = s['symbol'].replace('USDT', '')
            trend = "Uptrend ↑" if s['ema_fast'] > s['ema_slow'] else "Downtrend ↓"
            message += f"🚀 *{symbol}*: `${s['price']:,.2f}`\n"
            message += f"   EMA 12: `{s['ema_fast']:,.2f}` | EMA 26: `{s['ema_slow']:,.2f}`\n"
            message += f"   {trend}\n\n"

    # Dip Zone (YELLOW)
    if yellow_signals:
        message += "*🟡 DIP ZONE (Wait)*\n"
        for s in yellow_signals:
            symbol = s['symbol'].replace('USDT', '')
            message += f"⚠️ *{symbol}*: `${s['price']:,.2f}`\n"
            message += f"   Price below EMA 12 in uptrend - Potential dip\n\n"

    # Rally Zone (BLUE)
    if blue_signals:
        message += "*🔵 RALLY ZONE (Wait)*\n"
        for s in blue_signals:
            symbol = s['symbol'].replace('USDT', '')
            message += f"⚠️ *{symbol}*: `${s['price']:,.2f}`\n"
            message += f"   Price above EMA 12 in downtrend - Potential rally\n\n"

    # Sell Zone (RED)
    if red_signals:
        message += "*🔴 SELL ZONE (Bearish)*\n"
        for s in red_signals:
            symbol = s['symbol'].replace('USDT', '')
            trend = "Uptrend ↑" if s['ema_fast'] > s['ema_slow'] else "Downtrend ↓"
            message += f"🔻 *{symbol}*: `${s['price']:,.2f}`\n"
            message += f"   EMA 12: `{s['ema_fast']:,.2f}` | EMA 26: `{s['ema_slow']:,.2f}`\n"
            message += f"   {trend}\n\n"

    # Summary
    total = len(signals)
    bullish = len(green_signals)
    bearish = len(red_signals)
    neutral = len(yellow_signals) + len(blue_signals)

    message += "*📈 Summary:*\n"
    message += f"Bullish (Buy): `{bullish}/{total}`\n"
    message += f"Bearish (Sell): `{bearish}/{total}`\n"
    message += f"Neutral (Wait): `{neutral}/{total}`\n"

    # Market Sentiment
    if bullish > bearish:
        sentiment = "🟢 Bullish Bias"
    elif bearish > bullish:
        sentiment = "🔴 Bearish Bias"
    else:
        sentiment = "⚪ Neutral"

    message += f"\n*Market Sentiment*: {sentiment}"

    return message
