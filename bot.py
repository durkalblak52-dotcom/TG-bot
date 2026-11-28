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
from aiogram.exceptions import TelegramConflictError

# ================= НАСТРОЙКИ =================
BOT_TOKEN = os.getenv('BOT_TOKEN')
OWNER_ID = int(os.getenv('OWNER_ID'))
DB_PATH = "messages.db"
# ============================================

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
    
    try:
        # 1. Текст
        if message.text:
            await bot.send_message(OWNER_ID, f"📩 <b>{name}</b>:\n{message.text}")
            
        # 2. Одноразовое фото (TTL)
        elif message.photo and (message.has_media_spoiler or message.ttl_seconds):
            file_id = message.photo[-1].file_id
            await bot.send_photo(OWNER_ID, photo=file_id, caption=f"🔥 <b>Одноразовое фото</b> от {name}\n{message.caption or ''}")

        # 3. Обычное фото
        elif message.photo:
            file_id = message.photo[-1].file_id
            await bot.send_photo(OWNER_ID, photo=file_id, caption=f"📷 <b>{name}</b>\n{message.caption or ''}")

        # 4. Одноразовое видео (TTL)
        elif message.video and (message.has_media_spoiler or message.ttl_seconds):
            await bot.send_video(OWNER_ID, video=message.video.file_id, caption=f"🔥 <b>Одноразовое видео</b> от {name}\n{message.caption or ''}")

        # 5. Обычное видео
        elif message.video:
            await bot.send_video(OWNER_ID, video=message.video.file_id, caption=f"🎥 <b>{name}</b>\n{message.caption or ''}")

        # 6. Стикер
        elif message.sticker:
            await bot.send_sticker(OWNER_ID, sticker=message.sticker.file_id)
            await bot.send_message(OWNER_ID, f"👤 Стикер от: <b>{name}</b>")

        # 7. Голосовое сообщение
        elif message.voice:
            await bot.send_voice(OWNER_ID, voice=message.voice.file_id)
            await bot.send_message(OWNER_ID, f"🎤 Голосовое от: <b>{name}</b>")

        # 8. Видеокружок
        elif message.video_note:
            await bot.send_video_note(OWNER_ID, video_note=message.video_note.file_id)
            await bot.send_message(OWNER_ID, f"⭕️ Кружок от: <b>{name}</b>")

        # 9. Всё остальное (документы, гифки и т.д.)
        else:
            await bot.copy_message(chat_id=OWNER_ID, from_chat_id=message.chat.id, message_id=message.message_id)
            await bot.send_message(OWNER_ID, f"📁 Файл от: <b>{name}</b>")
            
    except Exception as e:
        logging.error(f"Ошибка пересылки: {e}")
        try:
            await bot.send_message(OWNER_ID, f"⚠️ Ошибка при пересылке от {name}:\n<code>{e}</code>")
        except:
            pass

# --- Фейковый сервер для Render ---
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
    
    while True:
        try:
            await dp.start_polling(
                bot, 
                allowed_updates=["message", "business_connection", "business_message", "edited_business_message", "deleted_business_messages"]
            )
        except TelegramConflictError:
            logging.warning("Конфликт копий бота. Ждем 5 секунд...")
            await asyncio.sleep(5)
        except Exception as e:
            logging.error(f"Ошибка: {e}")
            break

if __name__ == "__main__":
    asyncio.run(main())
