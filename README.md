# CDC Action Zone V3 Trading Bot

Cryptocurrency trading bot implementing CDC Action Zone V3 strategy with MACD and ZigZag indicators for Binance exchange.

## ✨ Features

- **🎯 CDC Action Zone V3 Strategy** - Trend-following with EMA 12/26
- **📊 Multi-Symbol Backtesting** - Test multiple pairs simultaneously
- **📱 Telegram Notifications** - Daily signals & zone change alerts
- **📈 Visualization** - TradingView-style charts with indicators
- **⏰ Scheduled Reports** - Daily automated reports at 7 AM
- **🔔 Real-time Alerts** - Immediate notification when zone changes to GREEN/RED

## 🚀 Quick Start

### 1. Installation
```bash
pip install -r requirements.txt
```

### 2. Configuration
```bash
# Copy environment template
cp .env.example .env

# Edit .env with your settings
# - BINANCE_API_KEY (for live trading)
# - BINANCE_API_SECRET (for live trading)
# - TELEGRAM_BOT_TOKEN (for notifications)
# - TELEGRAM_CHAT_ID (for notifications)
# - SYMBOL (e.g., BTCUSDT)
# - TIMEFRAME (e.g., 1d, 4h, 15m)
# - YEARS_BACK (for backtesting)
```

### 3. Run Scripts

**Multi-Symbol Backtest (No API keys required):**
```bash
python scripts/run_multi_backtest.py
```

**Single Symbol Backtest:**
```bash
python scripts/run_backtest.py
```

**Daily Signal Report with Telegram:**
```bash
python scripts/daily_report.py
```

**Generate Visualizations:**
```bash
# Single symbol
python scripts/visualize_backtest.py

# Multi-symbol comparison
python scripts/visualize_multi_backtest.py
```

**Live Trading (API keys required):**
```bash
python scripts/run_bot.py
```

---

## 📁 Project Structure

```
cdc_action_zone_bot/
├── scripts/                    # Main executable scripts
│   ├── run_bot.py             # Live trading (API keys required)
│   ├── run_backtest.py        # Single symbol backtesting
│   ├── run_multi_backtest.py  # Multi-symbol backtesting
│   ├── visualize_backtest.py  # Single symbol charts
│   ├── visualize_multi_backtest.py  # Multi-symbol charts
│   ├── daily_report.py        # Daily signal report + Telegram
│   ├── zone_alert.py          # Zone change monitoring
│   ├── test_telegram.py       # Test Telegram connection
│   └── run_daily_report.sh    # Shell script for cron
│
├── src/                        # Source code
│   ├── exchange.py            # Binance API wrapper (public_only supported)
│   ├── indicators.py          # CDC, MACD, ZigZag calculations
│   └── main.py                # Legacy main bot
│
├── config/                    # Configuration
│   └── settings.py            # Settings management
│
├── data/                      # Data storage
│   ├── logs/                  # Bot logs
│   ├── *.csv                  # Historical data with indicators
│   └── zone_states.json      # Zone state tracking
│
└── output/                    # Results & visualizations
    ├── images/                # Charts (PNG files)
    │   ├── multi_comparison_*.png
    │   ├── multi_ranking_*.png
    │   ├── multi_pnl_dist_*.png
    │   └── individual_*_*.png
    ├── *_trades_*.csv         # Trade history
    └── multi_symbol_summary_*.csv  # Performance summary
```

---

## 📊 Trading Strategy

### Entry/Exit Logic

**Entry (Zone Change TO GREEN):**
- Buy when CDC Action Zone changes to GREEN from other zones
- Detected by comparing current zone with previous zone

**Exit (Zone Change FROM GREEN or Stop Loss):**
- Sell when CDC Action Zone changes from GREEN
- Or when stop loss (2%) is triggered

### Indicators

1. **CDC Action Zone V3** (Primary)
   - GREEN: Buy zone (uptrend + price > EMA 12)
   - RED: Sell zone (downtrend + price < EMA 12)
   - YELLOW: Dip zone (uptrend + price <= EMA 12)
   - BLUE: Rally zone (downtrend + price >= EMA 12)

2. **MACD** (12, 26, 9) - Trend confirmation
3. **ZigZag** - Support/Resistance levels

---

## 📈 Backtest Results

### Multi-Symbol Performance (1d Timeframe, 3 Years)

| Symbol | Trades | Win Rate | Total Return | Final Balance |
|--------|--------|----------|--------------|---------------|
| ADAUSDT | 35 | 25.7% | +271.4% 🏆 | $37,140.67 |
| SOLUSDT | 39 | 38.5% | +260.5% 🥈 | $36,049.09 |
| BTCUSDT | 44 | 36.4% | +165.6% 🥉 | $26,558.50 |
| BNBUSDT | 58 | 32.8% | +57.2% | $15,718.05 |
| ETHUSDT | 42 | 21.4% | +31.7% | $13,160.77 |
| LAZIOUSDT | 46 | 26.1% | -24.4% | $7,564.46 |

**Average Return**: +127.0%
**Profitable Symbols**: 5/6 (83.3%)

---

## 📱 Telegram Notifications

### Setup

1. **Create Telegram Bot:**
   - Open Telegram and search for `@BotFather`
   - Send `/newbot` and follow instructions
   - Copy the bot token

2. **Get Chat ID:**
   - Search for `@userinfobot`
   - Send `/start`
   - Copy your chat ID

3. **Configure .env:**
   ```bash
   TELEGRAM_BOT_TOKEN=your_bot_token_here
   TELEGRAM_CHAT_ID=your_chat_id_here
   ```

4. **Test Connection:**
   ```bash
   python scripts/test_telegram.py
   ```

### Features

**Daily Signal Report (รันทุกวัน 7 โมง):**
- Current zone for all monitored symbols
- GREEN = Bullish/Buy signal
- RED = Bearish/Sell signal
- YELLOW = Dip in uptrend
- BLUE = Rally in downtrend
- Market sentiment summary

**Zone Change Alerts (แจ้งเตือนทันที):**
- 🟢 **BUY SIGNAL** - Zone changes TO GREEN
- 🔴 **SELL SIGNAL** - Zone changes TO RED
- Signal strength indicator (STRONG/MODERATE)
- Current price and EMA values

### Schedule Reports

**macOS/Linux:**
```bash
# Edit crontab
crontab -e

# Add line for daily 7 AM report
0 7 * * * /Users/coraline/Documents/cdc_action_zone_bot/scripts/run_daily_report.sh
```

**Manual Testing:**
```bash
# Run anytime
python scripts/daily_report.py

# Check logs
tail -f logs/daily_report.log
```

---

## 📖 Usage Examples

### Multi-Symbol Backtest
```bash
# Test all 6 symbols
python scripts/run_multi_backtest.py

# Output:
# - CSV files in output/ for each symbol
# - Summary comparison table
# - Raw data with indicators in data/
```

### Generate Charts
```bash
# Single symbol with CDC zones & equity curve
python scripts/visualize_backtest.py

# Multi-symbol comparison
python scripts/visualize_multi_backtest.py
```

### Zone Change Monitoring
```bash
# Check for zone changes and send alerts
python scripts/zone_alert.py
```

---

## ⚙️ Configuration

### Environment Variables (.env)

```bash
# Binance API
BINANCE_API_KEY=your_api_key_here
BINANCE_API_SECRET=your_api_secret_here

# Trading Settings
TESTNET=true
SYMBOL=BTCUSDT
TIMEFRAME=1d

# Backtesting
YEARS_BACK=3

# Risk Management
STOP_LOSS_PERCENT=2.0
POSITION_SIZE_PERCENT=5.0

# Telegram (for notifications)
TELEGRAM_BOT_TOKEN=your_token_here
TELEGRAM_CHAT_ID=your_chat_id_here

# Bot Settings
SLEEP_SECONDS=60
LOG_LEVEL=INFO
```

---

## 🧪 Testing

### Test Telegram Connection
```bash
python scripts/test_telegram.py
```

### Run Single Backtest
```bash
python scripts/run_backtest.py
```

### Visualize Results
```bash
python scripts/visualize_backtest.py
python scripts/visualize_multi_backtest.py
```

---

## ⚠️ Disclaimer

This bot is for educational purposes only. Cryptocurrency trading carries substantial risk of loss.

**Important Notes:**
- Past performance does not guarantee future results
- CDC Action Zone may repaint on TradingView
- Backtest results will differ from live performance
- Always test on Testnet first
- Use proper risk management
- Start with small position sizes
- Never invest more than you can afford to lose

---

## 📚 Additional Documentation

- `TELEGRAM_SETUP.md` - Complete Telegram setup guide
- `CLAUDE.md` - Developer documentation for Claude Code

---

## 📄 License

Educational Use Only
