import random
import string
import time
import hashlib
import hmac
import base64
import struct
import telebot
from telebot import types
import sqlite3
from datetime import datetime
from flask import Flask
from threading import Thread

# ================= CONFIGURATION =================
TOKEN = "8710250567:AAGlNXEebORVmQVNxQhUcruesskKrN2iSgQ"
ADMIN_ID = 8061525743
CHANNEL_USERNAME = "@DailyReportUpdate"
SUPPORT_ID = "@Tanjim_admin_support"

# বট অপ্টিমাইজেশন (Fast Polling)
bot = telebot.TeleBot(TOKEN, parse_mode="HTML", threaded=True, num_threads=30)
app = Flask('')

# ================= DATABASE =================
def get_db():
    conn = sqlite3.connect("users.db", check_same_thread=False)
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        balance REAL DEFAULT 0,
        joined_at TEXT
    )""")
    conn.commit()
    conn.close()

init_db()

# ================= UTILS =================
def generate_username():
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=6)) + "acc"

def generate_random_password():
    chars = string.ascii_letters + string.digits + "@#"
    return ''.join(random.choices(chars, k=12))

def get_totp_code(secret):
    try:
        secret = secret.replace(" ", "").upper()
        key = base64.b32decode(secret + '=' * ((8 - len(secret) % 8) % 8))
        counter = struct.pack('>Q', int(time.time() // 30))
        hmac_hash = hmac.new(key, counter, hashlib.sha1).digest()
        offset = hmac_hash[-1] & 0x0F
        code = (struct.unpack('>I', hmac_hash[offset:offset+4])[0] & 0x7FFFFFFF) % 1000000
        return f"{code:06d}"
    except:
        return "❌ Invalid Key"

# ================= KEYBOARDS =================
def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add("📋 কাজ", "💰 ব্যালেন্স", "🏦 টাকা উত্তোলন", "🏆 লিডারবোর্ড", "🎁 Invite & Earn", "📞 সাপোর্ট")
    return markup

# ================= HANDLERS =================
@bot.message_handler(commands=['start'])
def start(message):
    uid = message.from_user.id
    uname = message.from_user.first_name
    conn = get_db()
    conn.execute("INSERT OR IGNORE INTO users (user_id, username, joined_at) VALUES (?,?,?)", 
                 (uid, uname, datetime.now().isoformat()))
    conn.commit()
    conn.close()
    bot.send_message(message.chat.id, f"👋 স্বাগতম <b>{uname}</b>!", reply_markup=main_menu())

@bot.message_handler(func=lambda m: m.text == "📋 কাজ")
def task_list(message):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("📸 Instagram 2FA (৳2.50)", callback_data="ig_task"))
    bot.send_message(message.chat.id, "👇 নিচের থেকে টাস্কটি বেছে নিন:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "ig_task")
def start_task(call):
    user_id = call.from_user.id
    user_acc = generate_username()
    pass_acc = generate_random_password()
    
    text = f"🚀 <b>টাস্ক ডিটেইলস:</b>\n━━━━━━━━━━━━\n👤 <b>User:</b> <code>{user_acc}</code>\n🔑 <b>Pass:</b> <code>{pass_acc}</code>\n━━━━━━━━━━━━"
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("✅ Secret Key পাঠান", callback_data=f"key_{user_acc}"))
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("key_"))
def input_key(call):
    msg = bot.send_message(call.message.chat.id, "🔐 আপনার <b>2FA Secret Key</b> টি এখানে পেস্ট করুন:")
    bot.register_next_step_handler(msg, final_step)

def final_step(message):
    secret = message.text.strip()
    otp = get_totp_code(secret)
    bot.send_message(ADMIN_ID, f"🆕 <b>নতুন রিপোর্ট!</b>\nUID: <code>{message.from_user.id}</code>\nSecret: <code>{secret}</code>\nOTP: <code>{otp}</code>")
    bot.send_message(message.chat.id, "✅ আপনার রিপোর্ট জমা হয়েছে। অ্যাডমিন চেক করে টাকা যোগ করে দিবে।")

# ================= KEEP ALIVE =================
@app.route('/')
def index():
    return "Bot is alive and running!"

def run_flask():
    app.run(host='0.0.0.0', port=8080)

if __name__ == "__main__":
    # সার্ভার থ্রেড চালু
    Thread(target=run_flask).start()
    print("🚀 Bot Started Successfully!")
    # ইনফিনিটি পোলিং যাতে বট কখনো ক্র্যাশ না করে
    bot.infinity_polling(timeout=20, long_polling_timeout=10)
