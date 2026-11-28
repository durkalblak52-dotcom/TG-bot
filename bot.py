# -*- coding: utf-8 -*-
import asyncio
import logging
import os
import aiosqlite
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from aiogram import Bot, Dispatcher
from aiogram.types import Message
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramConflictError

BOT_TOKEN = os.getenv('BOT_TOKEN')
OWNER_ID = int(os.getenv('OWNER_ID'))
DB_PATH = "messages.db"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('CREATE TABLE IF NOT EXISTS logs (id INTEGER PRIMARY KEY, sender_name TEXT, text TEXT)')
        await db.commit()

@dp.business_message()
async def handle_business_message(message: Message):
    try:
        sender = message.from_user
        sender_name = sender.full_name if sender else "Unknown"
        
        text = message.text or message.caption or ""
        
        # Сохраняем текст в базу
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("INSERT INTO logs (sender_name, text) VALUES (?, ?)", (sender_name, text))
            await db.commit()

        # Отправляем текст
        if text:
            await bot.send_message(OWNER_ID, f"Msg from {sender_name}:\n{text}")
        else:
            await bot.send_message(OWNER_ID, f"Media from {sender_name}")

        # Отправляем медиа
        if message.photo:
            await bot.send_photo(OWNER_ID, photo=message.photo[-1].file_id)
        elif message.video:
            await bot.send_video(OWNER_ID, video=message.video.file_id)
        elif message.voice:
            await bot.send_voice(OWNER_ID, voice=message.voice.file_id)
        elif message.sticker:
            await bot.send_sticker(OWNER_ID, sticker=message.sticker.file_id)

    except Exception as e:
        logger.error(f"Error: {e}")

class DummyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")
    def log_message(self, format, *args):
        pass

def run_dummy_server():
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(("0.0.0.0", port), DummyHandler)
    server.serve_forever()

async def main():
    await init_db()
    threading.Thread(target=run_dummy_server, daemon=True).start()
    logger.info("Bot started...")
    
    while True:
        try:
            await dp.start_polling(
                bot,
                allowed_updates=["business_message"]
            )
        except TelegramConflictError:
            logger.warning("Conflict. Waiting...")
            await asyncio.sleep(5)
        except Exception as e:
            logger.error(f"Critical: {e}")
            break

if __name__ == "__main__":
    asyncio.run(main())
