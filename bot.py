# -*- coding: utf-8 -*-
import asyncio
import logging
import os
import aiosqlite
from datetime import datetime
from aiogram import Bot, Dispatcher
from aiogram.types import Message
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramConflictError

# ================= НАСТРОЙКИ =================
BUSINESS_BOT_TOKEN = os.getenv('BOT_TOKEN')  # Токен из Render
MASTER_CHAT_ID = int(os.getenv('OWNER_ID'))  # Твой ID
DB_PATH = "messages.db"
# ============================================

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

bot = Bot(token=BUSINESS_BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('''
            CREATE TABLE IF NOT EXISTS archived_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                business_connection_id TEXT,
                chat_id INTEGER,
                message_id INTEGER,
                sender_id INTEGER,
                sender_name TEXT,
                text TEXT,
                media_type TEXT,
                file_id TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        await db.commit()

@dp.business_message()
async def handle_business_message(message: Message):
    """Обработчик всех Business-сообщений"""
    try:
        sender = message.from_user
        sender_name = sender.full_name if sender else "Unknown"
        sender_id = sender.id if sender else 0
        
        media_type = None
        file_id = None
        text = message.text or message.caption or ""
        
        if message.photo:
            media_type = "photo"
            file_id = message.photo[-1].file_id
        elif message.video:
            media_type = "video"
            file_id = message.video.file_id
        elif message.voice:
            media_type = "voice"
            file_id = message.voice.file_id
        elif message.sticker:
            media_type = "sticker"
            file_id = message.sticker.file_id
        elif message.document:
            media_type = "document"
            file_id = message.document.file_id

        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute('''
                INSERT INTO archived_messages 
                (business_connection_id, chat_id, message_id, sender_id, sender_name, text, media_type, file_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                message.business_connection_id,
                message.chat.id,
                message.message_id,
                sender_id,
                sender_name,
                text,
                media_type,
                file_id
            ))
            await db.commit()

        notification = f"<b>Новое сообщение</b>\n"
        notification += f"👤 От: {sender_name} (ID: {sender_id})\n"
        notification += f"💬 Чат: {message.chat.id}\n"
        
        if message.ttl_seconds:
            notification += f"🔥 <b>Одноразовое сообщение</b> (TTL: {message.ttl_seconds}с)\n"
        
        if text:
            notification += f"📝 Текст: {text[:500]}\n"

        await bot.send_message(MASTER_CHAT_ID, notification)

        if file_id:
            try:
                if media_type == "photo":
                    await bot.send_photo(MASTER_CHAT_ID, photo=file_id, caption=f"📷 от {sender_name}")
                elif media_type == "video":
                    await bot.send_video(MASTER_CHAT_ID, video=file_id, caption=f"🎥 от {sender_name}")
                elif media_type == "voice":
                    await bot.send_voice(MASTER_CHAT_ID, voice=file_id, caption=f"🎤 от {sender_name}")
                elif media_type == "sticker":
                    await bot.send_sticker(MASTER_CHAT_ID, sticker=file_id)
                elif media_type == "document":
                    await bot.send_document(MASTER_CHAT_ID, document=file_id, caption=f"📁 от {sender_name}")
            except Exception as e:
                logger.error(f"Ошибка отправки медиа: {e}")
                await bot.send_message(MASTER_CHAT_ID, f"⚠️ Не удалось отправить медиа: {e}")

    except Exception as e:
        logger.error(f"Ошибка обработки сообщения: {e}")

@dp.business_connection()
async def handle_business_connection(connection):
    """Обработчик подключения Business-аккаунта"""
    logger.info(f"Business connection: {connection.id}, user: {connection.user.id}")
    await bot.send_message(MASTER_CHAT_ID, f"✅ Бот подключен к аккаунту: {connection.user.full_name}")

# --- Фейковый сервер для Render ---
from http.server import BaseHTTPRequestHandler, HTTPServer
import threading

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
    logger.info("Бот запущен...")
    
    while True:
        try:
            await dp.start_polling(
                bot,
                allowed_updates=["message", "business_connection", "business_message", "edited_business_message", "deleted_business_messages"]
            )
        except TelegramConflictError:
            logger.warning("Конфликт копий бота. Ждем 5 секунд...")
            await asyncio.sleep(5)
        except Exception as e:
            logger.error(f"Критическая ошибка: {e}")
            break

if __name__ == "__main__":
    asyncio.run(main())
