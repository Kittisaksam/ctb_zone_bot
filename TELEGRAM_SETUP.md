# Daily Report Setup with Telegram

สร้างระบบแจ้งเตือนผล backtest ทุกวันผ่าน Telegram

## 📱 การตั้งค่า Telegram

### 1. สร้าง Telegram Bot

1. เปิด Telegram และค้นหา `@BotFather`
2. ส่งข้อความ `/newbot`
3. ตั้งชื่อ bot (เช่น `cdc_trading_bot`)
4. BotFather จะส่ง **Bot Token** มาให้ (เช่น `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)
5. เก็บ Token นี้ไว้

### 2. หา Chat ID

1. ค้นหา `@userinfobot` ใน Telegram
2. ส่งข้อความ `/start`
3. Bot จะตอบกลับมาพร้อม **Chat ID** ของคุณ (เช่น `123456789`)
4. เก็บ Chat ID นี้ไว้

### 3. ตั้งค่า Environment Variables

แก้ไขไฟล์ `.env` (หรือสร้างจาก `.env.example`):

```bash
# Telegram Notification
TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz
TELEGRAM_CHAT_ID=123456789
```

## ⏰ การตั้งเวลา Schedule (ทุกวัน 6:00 โมงเช้า)

### macOS (cron)

1. เปิด Terminal และรัน:
```bash
crontab -e
```

2. เพิ่มบรรทัดนี้ (รันทุกวันเวลา 06:00):
```bash
0 6 * * * cd /Users/coraline/Documents/cdc_action_zone_bot && /opt/anaconda3/bin/python scripts/daily_report.py >> logs/daily_report.log 2>&1
```

3. บันทึกและออก (ใน vim: กด `ESC` พิมพ์ `:wq` แล้วกด `Enter`)

### ทดสอบ Cron Job

ตรวจสอบว่า cron ทำงาน:
```bash
# ดู cron jobs ทั้งหมด
crontab -l

# ดู log ล่าสุด
tail -f logs/daily_report.log
```

### Windows (Task Scheduler)

1. เปิด **Task Scheduler**
2. คลิก **Create Task**
3. **General tab**:
   - Name: `CDC Daily Report`
   - Select: `Run whether user is logged on or not`

4. **Triggers tab**:
   - Click `New`
   - Begin the task: `Daily`
   - Start: `06:00:00 AM`

5. **Actions tab**:
   - Click `New`
   - Program/script: `C:\path\to\python.exe`
   - Add arguments: `C:\path\to\cdc_action_zone_bot\scripts\daily_report.py`
   - Start in: `C:\path\to\cdc_action_zone_bot`

6. คลิก **OK**

### Linux (systemd timer)

สร้างไฟล์ `/etc/systemd/system/cdc-daily-report.service`:
```ini
[Unit]
Description=CDC Trading Bot Daily Report
After=network.target

[Service]
Type=oneshot
User=your_username
WorkingDirectory=/path/to/cdc_action_zone_bot
ExecStart=/usr/bin/python3 scripts/daily_report.py

[Install]
WantedBy=multi-user.target
```

สร้างไฟล์ `/etc/systemd/system/cdc-daily-report.timer`:
```ini
[Unit]
Description=CDC Trading Bot Daily Report Timer
Requires=cdc-daily-report.service

[Timer]
OnCalendar=*-*-* 06:00:00
Persistent=true

[Install]
WantedBy=timers.target
```

เปิดใช้งาน:
```bash
sudo systemctl enable cdc-daily-report.timer
sudo systemctl start cdc-daily-report.timer
```

## 🧪 ทดสอบรัน Script

รันแบบ manual เพื่อทดสอบ:

```bash
python scripts/daily_report.py
```

ตัวอย่างข้อความที่จะได้รับใน Telegram:

```
📊 CDC Daily Report - 1d
2024-01-17 06:00:00

🟢 Profitable Symbols:
🚀 ADA: +271.41% | Win: 25.7% | Trades: 35
🚀 SOL: +260.49% | Win: 38.5% | Trades: 39
📈 BTC: +165.59% | Win: 36.4% | Trades: 44
✅ BNB: +57.18% | Win: 32.8% | Trades: 58
✅ ETH: +31.66% | Win: 21.4% | Trades: 42

🔴 Loss-Making Symbols:
❌ LAZIO: -24.36% | Win: 26.1% | Trades: 46

📈 Summary:
Avg Return: +127.00%
Avg Win Rate: 30.1%
Profitable: 5/6

🏆 Best: ADA +271.41%
💀 Worst: LAZIO -24.36%

⚠️ Past performance does not guarantee future results.
```

## 🔍 การตรวจสอบ Logs

ดู logs ล่าสุด:
```bash
tail -f data/logs/bot.log
```

ค้นหา error:
```bash
grep -i error data/logs/bot.log
```

## ❓ การแก้ปัญหา

### Bot ไม่ส่งข้อความ

1. ตรวจสอบว่า `TELEGRAM_BOT_TOKEN` และ `TELEGRAM_CHAT_ID` ถูกต้อง
2. ลองส่งข้อความ manual ผ่าน API:
   ```bash
   curl -X POST "https://api.telegram.org/bot<TOKEN>/sendMessage" \
     -d "chat_id=<CHAT_ID>" \
     -d "text=Test message"
   ```
3. ตรวจสอบว่า bot ถูก start แล้ว (ส่ง `/start` ใน Telegram)

### Cron ไม่ทำงาน

1. ตรวจสอบ path ของ Python:
   ```bash
   which python
   ```
2. ตรวจสอบ permission ของ log directory:
   ```bash
   mkdir -p logs
   chmod 755 logs
   ```
3. เปลี่ยน timezone ถ้าจำเป็น (cron ใช้ UTC)
   ```bash
   TZ=Asia/Bangkok 0 6 * * * /path/to/python ...
   ```

## 📝 การปรับแต่ง

### เปลี่ยนเวลาแจ้งเตือน

แก้ cron expression:
- ทุกวัน 6 โมงเช้า: `0 6 * * *`
- ทุกวัน 8 โมงเช้า: `0 8 * * *`
- ทุกวันจันทร์ 6 โมง: `0 6 * * 1`
- ทุกวันละ 2 ครั้ง (6am, 6pm): `0 6,18 * * *`

### เปลี่ยน Symbols ที่ติดตาม

แก้ไฟล์ `scripts/daily_report.py`:
```python
symbols = ['BTCUSDT', 'ETHUSDT', 'ADAUSDT', ...]
```

### เพิ่ม/ลด Threshold สีเขียว/แดง

แก้ไฟล์ `scripts/daily_report.py`:
```python
profitable = [r for r in results_sorted if r['total_return'] > 0]  # > 0%
# เปลี่ยนเป็น > 10 ถ้าต้องการตัดที่ 10%
```

## 🔒 ความปลอดภัย

- **ห้าม** commit ไฟล์ `.env` ที่มี Bot Token และ Chat ID ลง git
- Bot Token เป็นคีย์ส่วนตัว คนอื่นจะใช้ส่งข้อความปลอมได้
- ตรวจสอบ `.gitignore` ว่ามี `.env` อยู่แล้ว

## ✅ Checklist ก่อนใช้งาน

- [ ] สร้าง Telegram Bot และได้ Token
- [ ] หา Chat ID ของตัวเอง
- [ ] ตั้งค่า `.env` พร้อม Telegram credentials
- [ ] ทดสอบรัน `python scripts/daily_report.py` แล้วได้รับข้อความ
- [ ] ตั้ง cron job หรือ task scheduler
- [ ] ตรวจสอบ logs ว่ารันทุกวันได้ปกติ

เรียบร้อย! ตอนนี้คุณจะได้รับรายงานทุกวันเวลา 6 โมงเช้า 🎉
