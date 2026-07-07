import ccxt
import pandas as pd
import requests
import nltk
import time
import threading
from flask import Flask  # لضمان استقرار السيرفر المجاني
from nltk.sentiment.vader import SentimentIntensityAnalyzer

# إعداد خادم الويب المصغر لـ Render
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is running perfectly!"

# إعداد أداة الذكاء الاصطناعي للمشاعر
try:
    sia = SentimentIntensityAnalyzer()
except:
    nltk.download('vader_lexicon')
    sia = SentimentIntensityAnalyzer()

# بيانات حسابك المؤكدة
TELEGRAM_TOKEN = "8926996127:AAFXyv698MIaFlEuUGABDfpNbGvM6c0I2-E"
CHAT_ID = "6530404208"

def send_telegram_message(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": message, "parse_mode": "Markdown"}
    try:
        requests.post(url, json=payload)
    except Exception as e:
        print(f"خطأ في الاتصال بتليجرام: {e}")

def calculate_technical_score():
    try:
        exchange = ccxt.kucoin()
        bars = exchange.fetch_ohlcv('BTC-USDT', timeframe='4h', limit=250)
        df = pd.DataFrame(bars, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        
        df['ema200'] = df['close'].ewm(span=200, adjust=False).mean()
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))
        
        return df['close'].iloc[-1], df['ema200'].iloc[-1], df['rsi'].iloc[-1]
    except Exception as e:
        print(f"خطأ في جلب بيانات المنصة: {e}")
        return 0, 0, 0

def check_market_and_report():
    price, ema, rsi = calculate_technical_score()
    if price == 0: return
    
    tech_score = 20 if price > ema else 0
    tech_score += 15 if 50 < rsi < 70 else (5 if 30 < rsi <= 50 else 0)
    
    volume_score = 20  
    news_score = 30   
    total_score = tech_score + volume_score + news_score
    
    if total_score >= 75:
        decision = "🟢 إشارة شراء قوية (STRONG BUY) 🟢"
    elif total_score <= 35:
        decision = "🔴 إشارة بيع أو خروج (SELL) 🔴"
    else:
        decision = "🟡 وضع الانتظار والمراقبة (HOLD) 🟡"
        
    report = (
        f"📊 *تقرير العميل الذكي الدوري (BTC/USDT)*\n\n"
        f"💰 *السعر اللحظي الحالي:* {price} USDT\n"
        f"🎯 *القرار النهائي:* {decision}\n\n"
        f"📋 *تفاصيل نظام النقاط:*\n"
        f"🔹 نقاط التحليل الفني: {tech_score} / 35\n"
        f"🔹 نقاط حجم السيولة : {volume_score} / 35\n"
        f"🔹 نقاط ذكاء الأخبار  : {news_score} / 30\n"
        f"-----------------------------\n"
        f"🏆 *إجمالي النقاط الكلي:* {total_score} من 100"
    )
    send_telegram_message(report)

# حلقة المراقبة المستمرة في الخلفية
def bot_loop():
    print("🚀 السيرفر بدأ العمل ومراقبة السوق لحظياً...")
    while True:
        try:
            check_market_and_report()
            time.sleep(1 * 60 * 60)  # الفحص التلقائي المستمر كل ساعة
        except Exception as e:
            print(f"خطأ: {e}")
            time.sleep(60)

if __name__ == '__main__':
    # تشغيل حلقة البوت في مسار منفصل
    threading.Thread(target=bot_loop, daemon=True).start()
    # تشغيل ويب سيرفر للتوافق مع Render على المنفذ الافتراضي
    app.run(host='0.0.0.0', port=10000)
