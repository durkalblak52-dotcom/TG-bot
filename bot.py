import asyncio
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

# ================= НАСТРОЙКИ =================
BOT_TOKEN = os.getenv('BOT_TOKEN')
OWNER_ID = int(os.getenv('OWNER_ID'))
DB_PATH = "messages.db"
# ============================================

logging.basicConfig(level=logging.INFO)

# Инициализация бота с поддержкой HTML и нужных обновлений
bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender_name TEXT,
                text TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()

@dp.message(CommandStart())
async def start_cmd(message: Message):
    await message.answer("Бот активирован и готов к работе.")

@dp.business_message()
async def handle_msg(message: Message):
    text = message.text or message.caption or "[Медиа/Стикер/Голос]"
    name = message.from_user.full_name if message.from_user else "Unknown"
    
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT INTO logs (sender_name, text) VALUES (?, ?)", (name, text))
        await db.commit()
        
    try:
        await bot.send_message(OWNER_ID, f"📩 <b>{name}</b>:\n{text}")
    except Exception as e:
        logging.error(f"Ошибка отправки владельцу: {e}")

# --- Фейковый сервер для Render (чтобы не ругался на порт) ---
def run_dummy_server():
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(("0.0.0.0", port), BaseHTTPRequestHandler)
    server.serve_forever()

async def main():
    await init_db()
    # Запускаем фейковый сервер в фоне
    threading.Thread(target=run_dummy_server, daemon=True).start()
    
    # Указываем Telegram, какие обновления мы хотим получать (включая Business)
    await dp.start_polling(
        bot, 
        allowed_updates=["message", "business_connection", "business_message", "edited_business_message", "deleted_business_messages"]
    )

if __name__ == "__main__":
    asyncio.run(main())
