import os
import threading
import requests
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from flask import Flask
from google import genai

BOT_TOKEN = os.getenv("BOT_TOKEN")
GEMINI_KEY = os.getenv("GEMINI_KEY")

bot = telebot.TeleBot(BOT_TOKEN)
ai = genai.Client(api_key=GEMINI_KEY)

# Remembers whether each user is in "weather" or "ai" mode
user_mode = {}

app = Flask(__name__)

@app.route("/")
def home():
    return "AtmosAI is alive!"

def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

def main_menu():
    markup = InlineKeyboardMarkup()
    markup.row(
        InlineKeyboardButton("🌤️ Live Weather", callback_data="mode_weather"),
        InlineKeyboardButton("🧠 Ask AI", callback_data="mode_ai")
    )
    markup.row(
        InlineKeyboardButton("ℹ️ About AtmosAI", callback_data="about")
    )
    return markup

def fetch_weather(city):
    geo = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city, "count": 1},
        timeout=10
    ).json()
    if "results" not in geo:
        return f"❌ City '{city}' not found. Try another city!"
    p = geo["results"][0]
    w = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={"latitude": p["latitude"], "longitude": p["longitude"], "current_weather": "true"},
        timeout=10
    ).json()["current_weather"]
    return (
        f"🌍 {p['name']}, {p.get('country', '')}\n"
        f"🌡️ Temperature: {w['temperature']}°C\n"
        f"💨 Wind Speed: {w['windspeed']} km/h"
    )

@bot.message_handler(commands=['start', 'menu', 'help'])
def welcome(message):
    user_mode[message.chat.id] = "ai"
    bot.send_message(
        message.chat.id,
        "👋 Welcome to AtmosAI!\n\nTap a button below or just type any question:",
        reply_markup=main_menu()
    )

@bot.callback_query_handler(func=lambda call: True)
def handle_buttons(call):
    chat_id = call.message.chat.id
    bot.answer_callback_query(call.id)

    if call.data == "mode_weather":
        user_mode[chat_id] = "weather"
        bot.send_message(chat_id, "🌤️ Weather Mode ON!\nSend any city name (e.g. Addis Ababa, Hawassa, Tokyo):")
    elif call.data == "mode_ai":
        user_mode[chat_id] = "ai"
        bot.send_message(chat_id, "🧠 AI Mode ON!\nAsk me anything (in English or Amharic):")
    elif call.data == "about":
        bot.send_message(
            chat_id,
            "🤖 AtmosAI v2.0\n\n"
            "• Powered by Python, Google Gemini AI & Open-Meteo APIs\n"
            "• Hosted 24/7 in the Cloud\n"
            "• Type /menu anytime to switch modes!",
            reply_markup=main_menu()
        )

@bot.message_handler(commands=['weather'])
def weather_cmd(message):
    city = message.text.replace("/weather", "").strip()
    if not city:
        user_mode[message.chat.id] = "weather"
        bot.reply_to(message, "🌤️ Send any city name (e.g. Addis Ababa):")
        return
    try:
        bot.reply_to(message, fetch_weather(city), reply_markup=main_menu())
    except Exception:
        bot.reply_to(message, "⚠️ Weather service error. Please try again!")

@bot.message_handler(func=lambda m: True)
def handle_text(message):
    if not message.text:
        return
    chat_id = message.chat.id
    mode = user_mode.get(chat_id, "ai")

    if mode == "weather":
        try:
            bot.send_chat_action(chat_id, "typing")
            bot.reply_to(message, fetch_weather(message.text.strip()), reply_markup=main_menu())
        except Exception:
            bot.reply_to(message, "⚠️ Weather service error. Try again!")
        return

    try:
        bot.send_chat_action(chat_id, "typing")
        res = ai.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=(
                "You are AtmosAI, a smart, friendly, and concise Telegram assistant. "
                "If the user writes in Amharic, reply naturally in Amharic. "
                f"User message: {message.text}"
            )
        )
        reply = res.text or "Sorry, I couldn't answer that."
        bot.reply_to(message, reply[:4000])
    except Exception as e:
        bot.reply_to(message, f"⚠️ AI Error: {e}")

if __name__ == "__main__":
    threading.Thread(target=run_web, daemon=True).start()
    print("✅ AtmosAI v2.0 is LIVE!")
    bot.infinity_polling()
