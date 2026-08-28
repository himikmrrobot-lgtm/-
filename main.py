import asyncio
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder

# ==================== НАСТРОЙКИ ====================
BOT_TOKEN = "8928578993:AAFIyQMSXa8auwpSWcjNm5wl8uJtGC9f8dQ"
ADMIN_ID = -1001522842569                  # Ваш Telegram ID (число)
CHANNEL_ID = -1004442819119          # ID закрытого канала
SUPPORT_USERNAME = "Fkusnatinafem"    # Юзернейм аккаунта поддержки (без @)

# file_id вашего стикера (можно узнать переслав стикер в @userinfobot)
STICKER_ID = "CAACAgIAAxkBAAEGcaJqkWtj7HsvXQSpkdiYlv-Ht8tPEQACRpYAAtBteUsrOYRnUtk_hT0E"    
# ===================================================

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# 1. Главный экран: Текст + Кнопки оплаты
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    builder = InlineKeyboardBuilder()
    builder.button(text="⭐ Звёзды (350)", callback_data="pay_stars")
    builder.button(text="💳 Рубли (600 ₽)", callback_data="pay_card")
    builder.adjust(2)

    text_message = (
        "🔒 **Добро пожаловать в закрытый канал!**\n\n"
        "Здесь вы получите доступ к эксклюзивному контенту и материалам.\n\n"
        "Выберите удобный способ оплаты ниже для получения доступа:"
    )

    await message.answer(
        text=text_message,
        reply_markup=builder.as_markup(),
        parse_mode="Markdown"
    )

# 2. Инструкция по оплате картой Сбера
@dp.callback_query(F.data == "pay_card")
async def pay_card_info(callback: types.CallbackQuery):
    await callback.answer()
    await callback.message.answer(
        "Переведите **600 рублей** на карту Сбербанка:\n\n"
        "💳 `2202208443740700` (Максим Николаевич)"
        "После перевода отправьте **скриншот чека** прямо в этот чат.",
        parse_mode="Markdown"
    )

# 3. Прием чека -> Отправка стикера, ссылки и кнопки Поддержки
@dp.message(F.photo)
async def handle_receipt(message: types.Message):
    user_id = message.from_user.id
    username = message.from_user.username or "без username"

    # Генерация одноразовой ссылки на канал
    invite_link = await bot.create_chat_invite_link(
        chat_id=CHANNEL_ID,
        member_limit=1
    )
    
    # 1. Отправляем милый стикер
    if STICKER_ID != "CAACAgIAAxkBAAE...":
        await message.answer_sticker(sticker=STICKER_ID)

    # 2. Кнопка «Поддержка» под сообщением
    builder = InlineKeyboardBuilder()
    builder.button(
        text="💬 Написать в поддержку", 
        url=f"https://t.me/{SUPPORT_USERNAME}"
    )

    # 3. Сообщение со ссылкой для входа
    await message.answer(
        f"✅ Чек принят! Ваша ссылка для входа в канал:\n{invite_link.invite_link}\n\n"
        f"⚠️ *Примечание:* Чек проходит модерацию. При отсутствии оплаты доступ будет аннулирован.",
        reply_markup=builder.as_markup(),
        parse_mode="Markdown"
    )

    # Отправка чека админу на проверку
    admin_builder = InlineKeyboardBuilder()
    admin_builder.button(
        text="❌ Чек фейк (Заблокировать)", 
        callback_data=f"revoke_{user_id}"
    )

    await bot.send_photo(
        chat_id=ADMIN_ID,
        photo=message.photo[-1].file_id,
        caption=(
            f"📥 **Новый чек на проверку!**\n\n"
            f"Пользователь: @{username}\n"
            f"ID: `{user_id}`\n\n"
            f"⚡ Доступ уже выдан."
        ),
        reply_markup=admin_builder.as_markup(),
        parse_mode="Markdown"
    )

# 4. Отклонение оплаты админом (кик из канала)
@dp.callback_query(F.data.startswith("revoke_"))
async def revoke_access(callback: types.CallbackQuery):
    user_id = int(callback.data.split("_")[1])
    
    try:
        await bot.ban_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
        await bot.unban_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
        
        await bot.send_message(
            chat_id=user_id,
            text="❌ Ваша оплата не подтвердилась. Вы были исключены из приватного канала."
        )
        
        await callback.answer("Пользователь исключен")
        await callback.message.edit_caption(
            caption=callback.message.caption + "\n\n🔴 **ОТКЛОНЕНО (Пользователь кикнут)**"
        )
    except Exception as e:
        await callback.answer(f"Ошибка при кике: {e}", show_alert=True)

# 5. Оплата Telegram Stars -> Выдача доступа + Стикер + Поддержка
@dp.callback_query(F.data == "pay_stars")
async def send_stars_invoice(callback: types.CallbackQuery):
    await callback.answer()
    await bot.send_invoice(
        chat_id=callback.from_user.id,
        title="Доступ в приватный канал",
        description="Разовый платеж за бессрочный доступ",
        payload="access_stars",
        currency="XTR",
        prices=[types.LabeledPrice(label="Доступ", amount=350)]
    )

@dp.pre_checkout_query()
async def pre_checkout_handler(query: types.PreCheckoutQuery):
    await query.answer(ok=True)

@dp.message(F.successful_payment)
async def successful_payment_handler(message: types.Message):
    invite_link = await bot.create_chat_invite_link(chat_id=CHANNEL_ID, member_limit=1)
    
    # 1. Отправляем стикер
    if STICKER_ID != "CAACAgIAAxkBAAE...":
        await message.answer_sticker(sticker=STICKER_ID)

    # 2. Кнопка поддержки
    builder = InlineKeyboardBuilder()
    builder.button(
        text="💬 Написать в поддержку", 
        url=f"https://t.me/{SUPPORT_USERNAME}"
    )

    await message.answer(
        f"✅ Оплата Telegram Stars прошла успешно!\n\n"
        f"Ваша ссылка для входа: {invite_link.invite_link}",
        reply_markup=builder.as_markup()
    )

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
