@dp.business_message()
async def handle_msg(message: Message):
    name = message.from_user.full_name if message.from_user else "Unknown"
    
    # Сохраняем текст в базу
    text = message.text or message.caption or "[Медиа]"
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT INTO logs (sender_name, text) VALUES (?, ?)", (name, text))
        await db.commit()
        
    try:
        # Пересылаем тебе точную копию сообщения (стикер, фото, текст)
        await bot.copy_message(
            chat_id=OWNER_ID,
            from_chat_id=message.chat.id,
            message_id=message.message_id
        )
        # Отправляем подпись, кто это написал
        await bot.send_message(OWNER_ID, f"👤 От: {name}")
    except Exception as e:
        logging.error(f"Ошибка отправки владельцу: {e}")
