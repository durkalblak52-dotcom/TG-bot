@import asyncio
import logging
import aiosqlite
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

BOT_TOKEN = os.getenv('BOT_TOKEN')
OWNER_ID = int(os.getenv('OWNER_ID'))
DB_PATH = "messages.db"

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('CREATE TABLE IF NOT EXISTS logs (id INTEGER PRIMARY KEY, sender_name TEXT, text TEXT)')
        await db.commit()

@dp.message(CommandStart())
async def start_cmd(message: Message):
    await message.answer("Бот активирован и готов к работе.")

@dp.business_message()
async def handle_msg(message: Message):
    name = message.from_user.full_name if message.from_user else "Unknown"
    text_for_db = message.text or message.caption or "[Медиа]"
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT INTO logs (sender_name, text) VALUES (?, ?)", (name, text_for_db))
        await db.commit()
    try:
        await bot.copy_message(chat_id=OWNER_ID, from_chat_id=message.chat.id, message_id=message.message_id)
        await bot.send_message(OWNER_ID, f"👤 От: <b>{name}</b>")
    except Exception as e:
        logging.error(f"Ошибка: {e}")

def run_dummy_server():
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(("0.0.0.0", port), BaseHTTPRequestHandler)
    server.serve_forever()

async def main():
    await init_db()
    threading.Thread(target=run_dummy_server, daemon=True).start()
    await dp.start_polling(bot, allowed_updates=["message", "business_connection", "business_message", "edited_business_message", "deleted_business_messages"])

if __name__ == "__main__":
    asyncio.run(main())
