# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a **cryptocurrency trading bot** implementing the CDC Action Zone V3 strategy for Binance exchange. The project combines three technical indicators:

1. **CDC Action Zone V3** - Uses EMA 12 & 26 to identify trading zones (GREEN=buy, RED=sell, YELLOW=dip, BLUE=rally)
2. **MACD (12, 26, 9)** - Confirms trend direction and momentum
3. **ZigZag** - Identifies swing highs/lows for support/resistance and stop loss placement

## Development Commands

### Installation
```bash
pip install -r requirements.txt
```

### Multi-Symbol Backtesting (No API keys required)
```bash
python scripts/run_multi_backtest.py
```

### Single Symbol Backtesting
```bash
python scripts/run_backtest.py
```

### Daily Signal Report with Telegram
```bash
python scripts/daily_report.py
```

### Zone Change Alert Monitoring
```bash
python scripts/zone_alert.py
```

### Test Telegram Connection
```bash
python scripts/test_telegram.py
```

### Generate Visualizations
```bash
# Single symbol
python scripts/visualize_backtest.py

# Multi-symbol comparison
python scripts/visualize_multi_backtest.py
```

### Live Trading (API keys required)
```bash
python scripts/run_bot.py
```

## Architecture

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
├── src/
│   ├── exchange.py            # Binance API wrapper (supports public_only=True)
│   ├── indicators.py          # CDC, MACD, ZigZag calculations
│   └── main.py                # Legacy main bot
├── config/
│   └── settings.py            # Settings with TIMEFRAME default: '1d'
├── data/
│   ├── logs/                  # Bot logs
│   ├── *.csv                  # Raw historical data with indicators
│   └── zone_states.json      # Zone state tracking (for change detection)
└── output/                    # Results & visualizations
    ├── images/                # Charts (PNG files)
    │   ├── multi_comparison_*.png
    │   ├── multi_ranking_*.png
    │   ├── multi_pnl_dist_*.png
    │   └── individual_*_*.png
    └── *_trades_*.csv         # Trade history
```

## Trading Logic

**Entry/Exit is based on CDC Zone Changes:**

**Long Entry:**
- Zone changes **TO GREEN** (from YELLOW, BLUE, or RED)

**Exit:**
- Zone changes **FROM GREEN** (to YELLOW, BLUE, or RED)
- OR Stop Loss (2%) is triggered

## Implementation Details

### CDC Action Zone (`src/indicators.py`)
- Returns a **Series** of zones for all rows (not just current zone)
- Calculates zone for each row based on EMA 12/26 position
- GREEN: uptrend AND price > EMA 12
- RED: downtrend AND price < EMA 12
- YELLOW: uptrend AND price <= EMA 12
- BLUE: downtrend AND price >= EMA 12

### Zone Change Detection
Both `scripts/run_backtest.py` and `scripts/run_bot.py` track `previous_zone` to detect changes:
- Entry when `current_zone == 'GREEN' and previous_zone != 'GREEN'`
- Exit when `current_zone != 'GREEN'`

### Exchange Layer (`src/exchange.py`)
- `connect(public_only=True)` - For backtesting and signal monitoring (no API keys needed)
- `connect()` - For live trading (requires API keys)
- Rate limiting: minimum 60 seconds between API calls

## Telegram Notification System

### Configuration
Required environment variables in `.env`:
- `TELEGRAM_BOT_TOKEN` - Bot token from @BotFather
- `TELEGRAM_CHAT_ID` - Chat ID from @userinfobot

### Scripts

**`scripts/test_telegram.py`** - Test connection and credentials
```bash
python scripts/test_telegram.py
```

**`scripts/daily_report.py`** - Daily signal report with current zones
- Fetches current signals for all monitored symbols (BTC, ETH, ADA, SOL, BNB, LAZIO)
- Sends formatted Telegram message showing:
  - GREEN zone symbols (Buy signals)
  - RED zone symbols (Sell signals)
  - YELLOW/BLUE zone symbols (Wait signals)
  - Market sentiment summary
- Checks for zone changes and sends immediate alerts
- Saves current zone states to `data/zone_states.json`

**`scripts/zone_alert.py`** - Standalone zone change monitoring
- Loads previous zones from JSON
- Compares with current zones
- Detects transitions TO GREEN (buy) or TO RED (sell)
- Classifies signal strength (STRONG for reversals, MODERATE for other changes)

### Zone State Tracking
- File: `data/zone_states.json`
- Format: `{"BTCUSDT": "GREEN", "ETHUSDT": "RED", ...}`
- Purpose: Track zone states between script runs for change detection
- Auto-created on first run

### Signal vs Backtesting
**Important distinction:**
- **Backtesting** (`run_backtest.py`, `run_multi_backtest.py`) - Historical simulation
- **Signal Monitoring** (`daily_report.py`, `zone_alert.py`) - Current market data only
  - Fetches latest 100 candles from Binance
  - Calculates indicators on current data
  - Does NOT use historical CSV files
  - Uses `public_only=True` (no API keys needed)

### Cron Scheduling
**macOS/Linux:**
```bash
# Edit crontab
crontab -e

# Add line for daily 7 AM report
0 7 * * * /Users/coraline/Documents/cdc_action_zone_bot/scripts/run_daily_report.sh
```

**Shell script wrapper** (`scripts/run_daily_report.sh`):
```bash
#!/bin/bash
cd /Users/coraline/Documents/cdc_action_zone_bot
/opt/anaconda3/bin/python scripts/daily_report.py >> logs/daily_report.log 2>&1
```

## Multi-Symbol Backtesting

### Script: `scripts/run_multi_backtest.py`
Tests multiple symbols simultaneously and generates:
- Individual CSV files with trade history for each symbol
- Raw data with indicators saved to `data/{SYMBOL}_{TIMEFRAME}_data.csv`
- Multi-symbol summary comparison table

### Supported Symbols
Default symbols: `['BTCUSDT', 'ETHUSDT', 'ADAUSDT', 'SOLUSDT', 'BNBUSDT', 'LAZIOUSDT']`

### Visualizations

**`scripts/visualize_multi_backtest.py`** generates:
1. **Comparison Charts** (4 quadrants):
   - Total Return (%)
   - Win Rate (%)
   - Number of Trades
   - Final Balance ($)
2. **Ranking Table**: Top 3 performers highlighted
3. **P&L Distribution**: Histograms of profit/loss per trade
4. **Individual Analysis**: 4-panel charts for each symbol
   - Price with CDC zones
   - MACD indicator
   - Equity curve
   - Trade entry/exit markers

All images saved to `output/images/` folder

## Critical Constraints

1. **Repainting Risk**: CDC Action Zone and ZigZag may repaint on TradingView - backtest results will differ from live performance

2. **Rate Limiting**: Binance API requires minimum 60+ seconds between calls - implemented in `src/exchange.py`

3. **Stop Loss**: 2% fixed stop loss (configurable via `STOP_LOSS_PERCENT`)

4. **Testing Protocol**: Use Binance Testnet for 2-4 weeks minimum before deploying with real funds

5. **API Security**: Never commit `.env` file - `.gitignore` includes it

## File Organization

- **Scripts** in `scripts/` - User-facing executable files
- **Source code** in `src/` - Core trading logic
- **Data** in `data/` - Raw data (not committed to git)
- **Output** in `output/` - Backtest results (not committed to git)
