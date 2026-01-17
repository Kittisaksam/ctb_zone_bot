สรุปแผนการพัฒนา **Bot Trade CDC Action Zone + MACD + ZigZag** ทั้งหมดครับ คุณสามารถนำไฟล์นี้ไปวางไว้ใน Root Folder ของโปรเจกต์ได้เลยครับ

```markdown
# Crypto Trading Bot: CDC Action Zone V3 Strategy

## บทนำ (Overview)
บอทเทรดอัตโนมัติที่พัฒนาด้วย Python โดยใช้กลยุทธ์การเทรดผสมผสานระหว่าง:
1.  **CDC Action Zone V3**: หาโซนสี (Green/Red/Yellow/Blue) จาก EMA 12 & 26
2.  **MACD (EMA 12/26)**: ยืนยันทิศทางของ Trend และ Momentum
3.  **ZigZag**: หาจุด Swing High/Swing Low เพื่อระบุจุด Support/Resistance และ Stop Loss
4.  **Exchange**: ใช้ **Binance** (แนะนำ Testnet) เนื่องจากมีข้อมูลครบถ้วนและ API แข็งแกร่ง

---

## 📁 โครงสร้างโปรเจกต์ (Folder Structure)

```text
cdc_bot/
├── .env                      # เก็บความลับ (API Key)
├── .gitignore                # ไฟล์ที่ Git ไม่ต้องเก็บ
├── README.md                 # ไฟล์นี้ (คำอธิบายโปรเจกต์)
├── requirements.txt          # List ของ Library ที่ต้องใช้
│
├── config/
│   ├── __init__.py
│   └── settings.py           # ตั้งค่าต่างๆ (Symbol, Timeframe)
│
├── data/                     # เก็บ Logs และข้อมูล
│   └── logs/
│
├── src/                      # Source Code หลัก
│   ├── __init__.py
│   ├── exchange.py           # คลาสเชื่อมต่อ Binance
│   ├── indicators.py         # คลาสคำนวณสูตร (CDC, MACD, ZigZag)
│   └── main.py               # จุดเริ่มต้นของ Bot (Loop)
│
└── tests/                    # โฟลเดอร์ทดสอบโค้ด
    ├── test_indicators.py
```

---

## การติดตั้ง (Installation)

### 1. ติดตั้ง Library
```bash
pip install -r requirements.txt
```
**List Library:**
- `python-binance`: เชื่อมต่อ Binance API
- `pandas`: จัดการข้อมูล DataFrame
- `numpy`: คำนวณทางคณิตศาสตร์
- `python-dotenv`: อ่านค่าจากไฟล์ .env

### 2. ตั้งค่า API Key
สร้างไฟล์ `.env` แล้วใส่ค่า:
```text
BINANCE_API_KEY=your_api_key
BINANCE_API_SECRET=your_secret_key
TESTNET=true
SYMBOL=BTCUSDT
TIMEFRAME=15m
```

---

## Logic การทำงานของระบบ (System Logic)

### 1. ดึงข้อมูล (`src/exchange.py`)
*   เชื่อมต่อ Binance ผ่าน REST API
*   ดึงข้อมูลราคา (OHLCV) แบบ Historical (ย้อนหลัง 200-500 แท่ง) เพื่อใช้คำนวณ Indicator
*   รองรับการดึงข้อมูลหลายคู่เงิน (เช่น BTC, ETH, SOL)

### 2. คำนวณสูตร (`src/indicators.py`)
ระบบจะนำข้อมูลราคาที่ได้มาผ่านการคำนวณ 3 สูตรหลัก:

#### A. CDC Action Zone V3 (สูตรหลัก)
*   **Input:** EMA 12 (Fast), EMA 26 (Slow)
*   **Logic:** เปรียบเทียบตำแหน่งราคากับเส้น EMA และ Trend
*   **Output:**
    *   🟢 **GREEN**: Buy Zone (Trend ขาขึ้น + Price > Fast EMA)
    *   🔴 **RED**: Sell Zone (Trend ขาลง + Price < Fast EMA)
    *   🟡 **YELLOW/ORANGE**: Dip (ช่วงหายตัวก่อนขาย)
    *   🔵 **BLUE/L.BLUE**: Rally (ช่วงดีดตัวขึ้น)

#### B. MACD (Confirmation)
*   **Input:** EMA 12, EMA 26, Signal 9
*   **Logic:** ดูการตัดกันของเส้น MACD และ Signal
*   **Output:** แนะนำการซื้อเมื่อ MACD CrossUp ในโซน Green

#### C. ZigZag (Swing Point)
*   **Input:** Depth (เช่น 7)
*   **Logic:** หาจุดสูงสุด (Pivot High) และต่ำสุด (Pivot Low)
*   **Output:** ใช้วาด Trendline หรือกำหนดจุด Stop Loss (SL) ใต้ Pivot Low ล่าสุด

### 3. สัญญาณการเทรด (`src/main.py`)
ระบบจะตัดสินใจซื้อขายโดยใช้ **AND Gate** (เงื่อนไขต้องครบถ้วน) เพื่อลดความเสี่ยง:

**Long Entry (ซื้อ):**
1.  **Zone** = `GREEN` (หรือกำลังจะเป็น GREEN)
2.  **MACD** = ตัดขึ้น (Golden Cross) หรือ Histogram เปลี่ยนเป็นบวก
3.  **ZigZag** = ราคาอยู่บริเวณ Support (Pivot Low ล่าสุด)

**Short Entry (ขาย):**
1.  **Zone** = `RED`
2.  **MACD** = ตัดลง (Death Cross)
3.  **ZigZag** = ราคาสัมผัส Resistance

---

## วิธีรันโปรแกรม

### 1. Backtest (ทดสอบย้อนหลัง)
ก่อนรันจริง ควรเทสสูตรกับข้อมูลย้อนหลังก่อน:
```bash
python tests/test_indicators.py
```

### 2. Run Bot (รันบอท)
```bash
python src/main.py
```

---

## ข้อควรระวัง (Risk Management)

1.  **Repainting**: สูตร ZigZag และบางส่วนของ CDC Action Zone บน TradingView มีการ Repainting (วาดลงไปย้อนหลัง) ให้ระมัดระวังความแตกต่างระหว่าง Backtest กับ Forward Test
2.  **Paper Trading**: ขอแนะนำให้รันบน **Testnet** หรือใช้ Paper Trading อย่างน้อย 2-4 สัปดาห์ก่อนใช้เงินจริง
3.  **Stop Loss (SL)**: บอทต้องมีการตั้ง Stop Loss อัตโนมัติ (แนะนำ 1-3% ของราคาเข้า) หรือใช้ Pivot Low จาก ZigZag
4.  **Rate Limit**: Binance API มีการจำกัดความถี่ในการเรียก (Rate Limit) อย่าตั้ง Sleep Time ต่ำเกินไป (แนะนำ 60 วินาทีขึ้นไป)

---

## License
สำหรับการศึกษาและพัฒนาส่วนตัวเท่านั้น (Educational Purpose Only)
```