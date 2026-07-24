import asyncio
import logging
from datetime import datetime, date
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, Message
from aiogram.enums import ParseMode

# Настройка логирования
logging.basicConfig(level=logging.INFO)

# Конфигурация бота
BOT_TOKEN = "8954465495:AAGu0RC6xogfpDDSuEdyvbr_QSklGgcD0sg"  # Замените на токен вашего бота
ADMIN_ID = 8161017993
PRIVATE_CHANNEL_LINK = "https://t.me/+lyHMe0599OtjYjEy"

# Инициализация бота и диспетчера
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# Статистика
daily_complaints = {}
total_complaints = 0
bot_active = True

# Состояния для FSM
class QuestionState(StatesGroup):
    waiting_for_question = State()
    waiting_for_response = State()
    waiting_for_announcement = State()

class AdminStates(StatesGroup):
    in_admin_panel = State()

# Клавиатуры
def get_main_keyboard():
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📄 Приватный канал", callback_data="private_channel")],
        [InlineKeyboardButton(text="📝 Написать вопрос", callback_data="write_question")],
        [InlineKeyboardButton(text="👨‍💻 Админ", callback_data="admin_panel")]
    ])
    return keyboard

def get_back_keyboard():
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Назад", callback_data="back_to_main")]
    ])
    return keyboard

def get_admin_response_keyboard(user_id: int):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="❌ Отклонить", callback_data=f"decline_{user_id}"),
            InlineKeyboardButton(text="✅ Принять", callback_data=f"accept_{user_id}")
        ]
    ])
    return keyboard

def get_admin_panel_keyboard():
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Статистика за день", callback_data="daily_stats")],
        [InlineKeyboardButton(text="📈 Общая статистика", callback_data="total_stats")],
        [InlineKeyboardButton(text="📢 Объявить", callback_data="make_announcement")],
        [InlineKeyboardButton(text="⏸ Приостановить бота", callback_data="pause_bot")],
        [InlineKeyboardButton(text="▶️ Запустить бота", callback_data="start_bot")],
        [InlineKeyboardButton(text="Назад", callback_data="back_to_main")]
    ])
    return keyboard

# Обработчик команды /start
@dp.message(Command("start"))
async def cmd_start(message: Message):
    if not bot_active and message.from_user.id != ADMIN_ID:
        await message.answer("Бот временно приостановлен. Попробуйте позже.")
        return
    
    welcome_text = (
        "👤 Добро пожаловать в Ceko team/hub\n"
        "Пиши жалобы, вопросы\n"
        "Или же заходи в наш канал по кнопке ниже"
    )
    await message.answer(welcome_text, reply_markup=get_main_keyboard())

# Обработчик кнопки "Приватный канал"
@dp.callback_query(F.data == "private_channel")
async def show_private_channel(callback: types.CallbackQuery):
    text = f"Наш приватный канал\n{PRIVATE_CHANNEL_LINK}"
    await callback.message.edit_text(text, reply_markup=get_back_keyboard())
    await callback.answer()

# Обработчик кнопки "Написать вопрос"
@dp.callback_query(F.data == "write_question")
async def start_question(callback: types.CallbackQuery, state: FSMContext):
    if not bot_active:
        await callback.answer("Бот временно приостановлен", show_alert=True)
        return
    
    await callback.message.edit_text(
        "Напиши любой текст Ceko team\nПринимаю фото, видео, голосовое, стикеры, текст",
        reply_markup=get_back_keyboard()
    )
    await state.set_state(QuestionState.waiting_for_question)
    await callback.answer()

# Обработчик получения вопроса от пользователя
@dp.message(StateFilter(QuestionState.waiting_for_question))
async def receive_question(message: Message, state: FSMContext):
    user = message.from_user
    username = f"@{user.username}" if user.username else f"{user.first_name} (ID: {user.id})"
    
    # Отправляем подтверждение пользователю
    await message.answer(
        "Ваш вопрос был отправлен Ceko team\nПрошу подождать ответа",
        reply_markup=get_back_keyboard()
    )
    
    # Сохраняем ID пользователя для ответа
    await state.update_data(user_id=user.id)
    await state.clear()
    
    # Отправляем сообщение админу
    admin_text = f"Новый вопрос от\n{username}\nСнизу"
    await bot.send_message(
        ADMIN_ID,
        admin_text,
        reply_markup=get_admin_response_keyboard(user.id)
    )
    
    # Пересылаем сообщение пользователя админу
    if message.content_type == "text":
        await bot.send_message(ADMIN_ID, message.text)
    elif message.content_type == "photo":
        await bot.send_photo(ADMIN_ID, message.photo[-1].file_id, caption=message.caption or "")
    elif message.content_type == "video":
        await bot.send_video(ADMIN_ID, message.video.file_id, caption=message.caption or "")
    elif message.content_type == "voice":
        await bot.send_voice(ADMIN_ID, message.voice.file_id)
    elif message.content_type == "sticker":
        await bot.send_sticker(ADMIN_ID, message.sticker.file_id)
    elif message.content_type == "document":
        await bot.send_document(ADMIN_ID, message.document.file_id, caption=message.caption or "")
    else:
        await bot.send_message(ADMIN_ID, f"Получен неподдерживаемый тип сообщения: {message.content_type}")
    
    # Обновляем статистику
    today = date.today()
    daily_complaints[today] = daily_complaints.get(today, 0) + 1
    global total_complaints
    total_complaints += 1

# Обработчик кнопки "Отклонить"
@dp.callback_query(F.data.startswith("decline_"))
async def decline_question(callback: types.CallbackQuery):
    user_id = int(callback.data.split("_")[1])
    await bot.send_message(
        user_id,
        "Ceko team отклонил ваш вопрос",
        reply_markup=get_back_keyboard()
    )
    await callback.message.edit_text(callback.message.text + "\n\n❌ Отклонено")
    await callback.answer("Вопрос отклонен")

# Обработчик кнопки "Принять"
@dp.callback_query(F.data.startswith("accept_"))
async def accept_question(callback: types.CallbackQuery, state: FSMContext):
    user_id = int(callback.data.split("_")[1])
    await state.update_data(responding_to=user_id)
    await state.set_state(QuestionState.waiting_for_response)
    
    await callback.message.edit_text(
        "Напишите ваш ответ\nПринимаю все",
        reply_markup=get_back_keyboard()
    )
    await callback.answer()

# Обработчик ответа админа
@dp.message(StateFilter(QuestionState.waiting_for_response))
async def send_admin_response(message: Message, state: FSMContext):
    data = await state.get_data()
    user_id = data.get("responding_to")
    
    if not user_id:
        await message.answer("Ошибка: не найден ID пользователя")
        return
    
    # Отправляем ответ пользователю
    await bot.send_message(user_id, "Ответ от Ceko team:")
    
    if message.content_type == "text":
        await bot.send_message(user_id, message.text, reply_markup=get_back_keyboard())
    elif message.content_type == "photo":
        await bot.send_photo(user_id, message.photo[-1].file_id, caption=message.caption or "", reply_markup=get_back_keyboard())
    elif message.content_type == "video":
        await bot.send_video(user_id, message.video.file_id, caption=message.caption or "", reply_markup=get_back_keyboard())
    elif message.content_type == "voice":
        await bot.send_voice(user_id, message.voice.file_id, reply_markup=get_back_keyboard())
    elif message.content_type == "sticker":
        await bot.send_sticker(user_id, message.sticker.file_id, reply_markup=get_back_keyboard())
    elif message.content_type == "document":
        await bot.send_document(user_id, message.document.file_id, caption=message.caption or "", reply_markup=get_back_keyboard())
    
    await message.answer("Ответ отправлен пользователю")
    await state.clear()

# Обработчик кнопки "Админ"
@dp.callback_query(F.data == "admin_panel")
async def admin_panel(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("У вас нет доступа к админ-панели", show_alert=True)
        return
    
    await callback.message.edit_text(
        "👨‍💻 Админ-панель\nВыберите действие:",
        reply_markup=get_admin_panel_keyboard()
    )
    await callback.answer()

# Статистика за день
@dp.callback_query(F.data == "daily_stats")
async def show_daily_stats(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    today = date.today()
    count = daily_complaints.get(today, 0)
    
    text = f"📊 Статистика за сегодня ({today.strftime('%d.%m.%Y')})\nВыполнено жалоб: {count}"
    await callback.message.edit_text(text, reply_markup=get_admin_panel_keyboard())
    await callback.answer()

# Общая статистика
@dp.callback_query(F.data == "total_stats")
async def show_total_stats(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    text = f"📈 Общая статистика за все время\nВсего жалоб: {total_complaints}"
    await callback.message.edit_text(text, reply_markup=get_admin_panel_keyboard())
    await callback.answer()

# Объявление
@dp.callback_query(F.data == "make_announcement")
async def start_announcement(callback: types.CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    await callback.message.edit_text(
        "Напишите текст объявления, которое будет отправлено всем пользователям",
        reply_markup=get_back_keyboard()
    )
    await state.set_state(QuestionState.waiting_for_announcement)
    await callback.answer()

# Отправка объявления (упрощенная версия - отправка только тем, кто писал боту)
@dp.message(StateFilter(QuestionState.waiting_for_announcement))
async def send_announcement(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    
    # В реальном приложении здесь должна быть база данных пользователей
    # Для демонстрации просто покажем текст
    await message.answer(
        f"Объявление готово к отправке:\n\n{message.text}\n\n"
        "В реальном приложении это будет отправлено всем пользователям.",
        reply_markup=get_admin_panel_keyboard()
    )
    await state.clear()

# Приостановка бота
@dp.callback_query(F.data == "pause_bot")
async def pause_bot(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    global bot_active
    bot_active = False
    await callback.message.edit_text(
        "⏸ Бот приостановлен. Пользователи не смогут отправлять вопросы.",
        reply_markup=get_admin_panel_keyboard()
    )
    await callback.answer()

# Запуск бота
@dp.callback_query(F.data == "start_bot")
async def start_bot(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    global bot_active
    bot_active = True
    await callback.message.edit_text(
        "▶️ Бот запущен и готов к работе!",
        reply_markup=get_admin_panel_keyboard()
    )
    await callback.answer()

# Кнопка "Назад"
@dp.callback_query(F.data == "back_to_main")
async def back_to_main(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    welcome_text = (
        "👤 Добро пожаловать в Ceko team/hub\n"
        "Пиши жалобы, вопросы\n"
        "Или же заходи в наш канал по кнопке ниже"
    )
    await callback.message.edit_text(welcome_text, reply_markup=get_main_keyboard())
    await callback.answer()

# Обработчик всех callback-запросов для кнопки "Назад" внутри админ-панели
@dp.callback_query(F.data == "back_to_main", StateFilter(QuestionState.waiting_for_response))
async def back_from_response(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    welcome_text = (
        "👤 Добро пожаловать в Ceko team/hub\n"
        "Пиши жалобы, вопросы\n"
        "Или же заходи в наш канал по кнопке ниже"
    )
    await callback.message.edit_text(welcome_text, reply_markup=get_main_keyboard())
    await callback.answer()

async def main():
    print("Бот запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())