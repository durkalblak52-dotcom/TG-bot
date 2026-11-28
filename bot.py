import asyncio
import logging
import aiosqlite
import os
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message
from http.server import BaseHTTPRequestHandler, HTTPServer
import threading

BOT_TOKEN = os.getenv('BOT_TOKEN')
OWNER_ID = int(os.getenv('OWNER_ID'))

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

async def init_db():
    async with aiosqlite.connect('messages.db') as db:
        await db.execute('CREATE TABLE IF NOT EXISTS logs (id INTEGER PRIMARY KEY, sender_name TEXT, text TEXT)')
        await db.commit()

@dp.message(CommandStart())
async def start_cmd(message: Message):
    await message.answer('Бот активирован.')

@dp.business_message()
async def handle_msg(message: Message):
    text = message.text or message.caption or '[Медиа]'
    name = message.from_user.full_name if message.from_user else 'Unknown'
    async with aiosqlite.connect('messages.db') as db:
        await db.execute('INSERT INTO logs (sender_name, text) VALUES (?, ?)', (name, text))
        await db.commit()
    try:
        await bot.send_message(OWNER_ID, f'📩 {name}: {text}')
    except Exception as e:
        logging.error(f"Error sending to owner: {e}")

# --- Фейковый сервер для Render ---
def run_dummy_server():
    port = int(os.environ.get('PORT', 8080))
    server = HTTPServer(('0.0.0.0', port), BaseHTTPRequestHandler)
    server.serve_forever()

async def main():
    await init_db()
    # Запускаем фейковый сервер в фоне, чтобы Render не ругался на порт
    threading.Thread(target=run_dummy_server, daemon=True).start()
    # Запускаем бота
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())
