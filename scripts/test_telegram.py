#!/usr/bin/env python3
"""Test Telegram Bot Connection.

Usage: python scripts/test_telegram.py
"""

import logging
import os
import sys
import traceback

import requests

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)


def test_telegram() -> bool:
    """Test Telegram bot connection.

    Returns:
        True if test passes, False otherwise
    """
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
    chat_id = os.getenv('TELEGRAM_CHAT_ID')

    print("=" * 60)
    print("TELEGRAM CONNECTION TEST")
    print("=" * 60)

    # Check credentials
    if not bot_token:
        print("❌ TELEGRAM_BOT_TOKEN not found in .env file")
        print("\n📝 To set up:")
        print("1. Open Telegram and search for @BotFather")
        print("2. Send /newbot and follow instructions")
        print("3. Copy the bot token to .env file:")
        print("   TELEGRAM_BOT_TOKEN=123456789:ABCdefGHI...")
        return False

    if not chat_id:
        print("❌ TELEGRAM_CHAT_ID not found in .env file")
        print("\n📝 To get Chat ID:")
        print("1. Open Telegram and search for @userinfobot")
        print("2. Send /start")
        print("3. Copy the chat ID to .env file:")
        print("   TELEGRAM_CHAT_ID=123456789")
        return False

    print(f"✅ Credentials found")
    print(f"   Bot Token: {bot_token[:20]}...")
    print(f"   Chat ID: {chat_id}")

    # Test getMe API
    print("\n🔍 Testing bot info...")
    try:
        response = requests.get(f"https://api.telegram.org/bot{bot_token}/getMe", timeout=10)
        response.raise_for_status()
        data = response.json()

        if data['ok']:
            bot_info = data['result']
            print(f"✅ Bot connected successfully!")
            print(f"   Bot Name: {bot_info['first_name']}")
            print(f"   Bot Username: @{bot_info['username']}")
        else:
            print(f"❌ Bot error: {data.get('description', 'Unknown error')}")
            return False

    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return False

    # Test sendMessage
    print("\n📨 Sending test message...")
    try:
        message = (
            f"🤖 *CDC Trading Bot Test*\n\n"
            f"✅ Telegram notification is working!\n\n"
            f"Timestamp: `{sys.argv[0]}`\n"
            f"Ready for daily reports 🚀"
        )

        response = requests.post(
            f"https://api.telegram.org/bot{bot_token}/sendMessage",
            json={'chat_id': chat_id, 'text': message, 'parse_mode': 'Markdown'},
            timeout=10
        )
        response.raise_for_status()
        result = response.json()

        if result['ok']:
            print("✅ Test message sent successfully!")
            print(f"   Message ID: {result['message_id']}")
            print(f"   Check your Telegram 📱")
            return True

        print(f"❌ Send failed: {result.get('description', 'Unknown error')}")
        print("\n💡 Tips:")
        print("   - Make sure you've started a chat with your bot")
        print("   - Send /start to your bot in Telegram")
        return False

    except Exception as e:
        print(f"❌ Send failed: {e}")
        print("\n💡 Troubleshooting:")
        print("   - Check your chat ID is correct")
        print("   - Make sure you've messaged the bot first (send /start)")
        print(f"   - Try sending a message manually:")
        print(f"     curl -X POST 'https://api.telegram.org/bot{bot_token}/sendMessage' \\")
        print(f"       -d 'chat_id={chat_id}' \\")
        print(f"       -d 'text=Test'")
        return False


def main() -> int:
    """Main entry point.

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    try:
        success = test_telegram()
        print("\n" + "=" * 60)
        if success:
            print("✅ TEST PASSED - Telegram is ready!")
            print("   You can now run: python scripts/daily_report.py")
        else:
            print("❌ TEST FAILED - Please fix the issues above")
        print("=" * 60)
        return 0 if success else 1
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
