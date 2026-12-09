import os
import requests
import telebot
from google import genai

BOT_TOKEN = os.getenv("BOT_TOKEN")
GEMINI_KEY = os.getenv("GEMINI_KEY")

bot = telebot.TeleBot(BOT_TOKEN)
ai = genai.Client(api_key=GEMINI_KEY)

@bot.message_handler(commands=['start', 'help'])
def welcome(message):
    bot.reply_to(
        message,
        "👋 Hi! I am AtmosAI.\n"
        "• Ask me ANY question and my AI brain will answer!\n"
        "• Or type /weather Addis Ababa for live weather!"
    )

@bot.message_handler(commands=['weather'])
def weather(message):
    city = message.text.replace("/weather", "").strip()
    if not city:
        bot.reply_to(message, "Please add a city! Example: /weather Addis Ababa")
        return
    try:
        geo = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1},
            timeout=10
        ).json()
        if "results" not in geo:
            bot.reply_to(message, "❌ City not found. Try again!")
            return
        p = geo["results"][0]
        w = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={"latitude": p["latitude"], "longitude": p["longitude"], "current_weather": "true"},
            timeout=10
        ).json()["current_weather"]
        bot.reply_to(
            message,
            f"🌍 {p['name']}, {p.get('country', '')}\n"
            f"🌡️ Temp: {w['temperature']}°C\n"
            f"💨 Wind: {w['windspeed']} km/h"
        )
    except Exception:
        bot.reply_to(message, "⚠️ Weather service error. Please try again!")

@bot.message_handler(func=lambda m: True)
def ask_ai(message):
    if not message.text:
        return
    try:
        bot.send_chat_action(message.chat.id, "typing")
        res = ai.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=f"You are AtmosAI, a helpful and concise Telegram assistant. Reply clearly to: {message.text}"
        )
        reply = res.text or "Sorry, I couldn't answer that."
        bot.reply_to(message, reply[:4000])
    except Exception as e:
        bot.reply_to(message, f"⚠️ AI Error: {e}")

if __name__ == "__main__":
    print("✅ AtmosAI is LIVE!")
    bot.infinity_polling()
