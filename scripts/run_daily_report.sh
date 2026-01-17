#!/bin/bash
# CDC Trading Bot - Daily Report Launcher

cd /Users/coraline/Documents/cdc_action_zone_bot
/opt/anaconda3/bin/python scripts/daily_report.py >> logs/daily_report.log 2>&1
