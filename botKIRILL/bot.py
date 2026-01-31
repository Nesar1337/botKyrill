import asyncio
import json
import logging
import os
from datetime import datetime
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message, KeyboardButton, ReplyKeyboardMarkup, WebAppInfo,
    InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
)
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder

# --- КОНФИГУРАЦИЯ ---
TOKEN = "8593090158:AAFo_9wicMoG0yFdDN4r2DdO4MFLtD_DzXc"  # Вставьте сюда токен
WEB_APP_URL = "https://your-site.github.io/index.html"  # Вставьте ссылку на ваш index.html
ADMIN_ID = 930026691
DB_FILE = "shop_db.json"

# --- ДАННЫЕ ТОВАРОВ (Для умного подбора) ---
# Структура: [Крепкость, Сладость, Насыщенность, Холод]
PRODUCTS_DATA = [
    {"id": 1, "name": "WAKA DUO (25k)", "specs": [8, 8, 9, 7], "price": 1900},
    {"id": 2, "name": "WAKA XLAND (35k)", "specs": [8, 7, 8, 5], "price": 1800},
    {"id": 3, "name": "WAKA BLAST (38k)", "specs": [9, 9, 10, 6], "price": 1900},
    {"id": 4, "name": "WAKA SOPRO (20k)", "specs": [9, 6, 8, 6], "price": 1700},
    {"id": 5, "name": "WAKA (60k)", "specs": [8, 7, 7, 8], "price": 1800},
    {"id": 6, "name": "VOZOL STAR (46k)", "specs": [7, 7, 10, 8], "price": 2000},
    {"id": 7, "name": "VOZOL STAR (20k)", "specs": [6, 8, 8, 7], "price": 1500},
    {"id": 8, "name": "VOZOL VISTA (20k)", "specs": [7, 9, 9, 5], "price": 1400},
    {"id": 9, "name": "LOST MARY BM16000", "specs": [5, 8, 7, 6], "price": 1700},
    {"id": 10, "name": "LOST MARY MIXED (25k)", "specs": [5, 10, 9, 4], "price": 1800},
    {"id": 11, "name": "HUSKY SPACE (20k)", "specs": [9, 6, 9, 10], "price": 1200},
    {"id": 12, "name": "CHILLAX SHAKE (25k)", "specs": [6, 9, 8, 7], "price": 1000},
    {"id": 13, "name": "PUFFMI FLORA (25k)", "specs": [5, 5, 6, 4], "price": 1900},
    {"id": 14, "name": "BOU VAST (18k)", "specs": [6, 7, 7, 5], "price": 1300},
    {"id": 15, "name": "MON M40 (40k)", "specs": [7, 8, 8, 6], "price": 1400},
    {"id": 16, "name": "GTM BAR (20k)", "specs": [7, 7, 8, 6], "price": 1500},
]

# --- ЛОГИРОВАНИЕ И ИНИЦИАЛИЗАЦИЯ ---
logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN)
dp = Dispatcher()
router = Router()
dp.include_router(router)

# --- РАБОТА С БАЗОЙ ДАННЫХ ---
def load_db():
    if not os.path.exists(DB_FILE):
        return {"orders": {}, "users": {}}
    with open(DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_db(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

# --- FSM ДЛЯ ОПРОСА ---
class QuizState(StatesGroup):
    strength = State()
    sweetness = State()
    saturation = State()
    ice = State()

# --- КЛАВИАТУРЫ ---
def get_main_kb():
    builder = ReplyKeyboardBuilder()
    # Кнопка Web App
    builder.add(KeyboardButton(text="🛒 Открыть магазин", web_app=WebAppInfo(url=WEB_APP_URL)))
    builder.add(KeyboardButton(text="🧞 Умный подбор"))
    builder.add(KeyboardButton(text="📦 Мои заказы (История)"))
    builder.adjust(1, 2)
    return builder.as_markup(resize_keyboard=True)

def get_admin_kb(order_id, current_status):
    statuses = {
        "accepted": "✅ Принят",
        "delivery": "🚚 В пути",
        "done": "📦 Выполнен",
        "cancel": "❌ Отмена"
    }
    builder = InlineKeyboardBuilder()
    for code, text in statuses.items():
        if code != current_status:
            builder.add(InlineKeyboardButton(text=text, callback_data=f"status_{order_id}_{code}"))
    builder.adjust(2)
    return builder.as_markup()

# --- ХЕНДЛЕРЫ: СТАРТ И МЕНЮ ---
@router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "Добро пожаловать в Vape Shop! 💨\n\n"
        "Нажмите кнопку меню слева или выберите действие ниже.",
        reply_markup=get_main_kb()
    )

# --- ХЕНДЛЕРЫ: УМНЫЙ ПОДБОР ---
@router.message(F.text == "🧞 Умный подбор")
async def start_quiz(message: Message, state: FSMContext):
    await message.answer("Оцените желаемую КРЕПОСТЬ от 1 до 10:")
    await state.set_state(QuizState.strength)

@router.message(QuizState.strength)
async def process_strength(message: Message, state: FSMContext):
    if not message.text.isdigit(): return await message.answer("Введите число!")
    await state.update_data(strength=int(message.text))
    await message.answer("Оцените СЛАДОСТЬ (1-10):")
    await state.set_state(QuizState.sweetness)

@router.message(QuizState.sweetness)
async def process_sweetness(message: Message, state: FSMContext):
    if not message.text.isdigit(): return await message.answer("Введите число!")
    await state.update_data(sweetness=int(message.text))
    await message.answer("Оцените НАСЫЩЕННОСТЬ (1-10):")
    await state.set_state(QuizState.saturation)

@router.message(QuizState.saturation)
async def process_saturation(message: Message, state: FSMContext):
    if not message.text.isdigit(): return await message.answer("Введите число!")
    await state.update_data(saturation=int(message.text))
    await message.answer("Оцените ХОЛОД (1-10):")
    await state.set_state(QuizState.ice)

@router.message(QuizState.ice)
async def process_ice(message: Message, state: FSMContext):
    if not message.text.isdigit(): return await message.answer("Введите число!")
    data = await state.get_data()
    user_prefs = [data['strength'], data['sweetness'], int(message.text), int(message.text)] # ice is last input
    
    # Алгоритм подбора (наименьшая разница)
    best_match = None
    min_diff = float('inf')
    
    for product in PRODUCTS_DATA:
        # Сумма модулей разностей характеристик
        diff = sum(abs(u - p) for u, p in zip(user_prefs, product['specs']))
        if diff < min_diff:
            min_diff = diff
            best_match = product
            
    await state.clear()
    
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="🛒 Показать весь ассортимент", web_app=WebAppInfo(url=WEB_APP_URL)))
    
    await message.answer(
        f"🔥 Лучший выбор для вас:\n\n"
        f"<b>{best_match['name']}</b>\n"
        f"Цена: {best_match['price']}₽\n"
        f"Характеристики: {best_match['specs']}",
        parse_mode="HTML",
        reply_markup=builder.as_markup()
    )

# --- ХЕНДЛЕРЫ: WEB APP (ЗАКАЗ) ---
@router.message(F.content_type == "web_app_data")
async def web_app_order(message: Message):
    try:
        data = json.loads(message.web_app_data.data)
        user = message.from_user
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Генерация ID заказа
        db = load_db()
        order_id = str(len(db["orders"]) + 1000)
        
        # Формирование текста
        cart_text = ""
        total_price = 0
        for item in data['items']:
            item_sum = int(item['price']) * int(item['quantity'])
            total_price += item_sum
            cart_text += f"▫️ {item['name']} | {item['flavor']} | {item['quantity']} шт. = {item_sum}₽\n"
            
        order_details = {
            "id": order_id,
            "user_id": user.id,
            "username": user.username,
            "items": data['items'],
            "total": total_price,
            "date": timestamp,
            "status": "created"
        }
        
        # Сохранение
        db["orders"][order_id] = order_details
        if str(user.id) not in db["users"]:
            db["users"][str(user.id)] = []
        db["users"][str(user.id)].append(order_id)
        save_db(db)
        
        # Ответ пользователю
        await message.answer(
            f"✅ Заказ #{order_id} принят!\nСумма: {total_price}₽\nОжидайте подтверждения.",
            reply_markup=get_main_kb()
        )
        
        # Сообщение админу
        admin_text = (
            f"🆕 <b>Новый заказ #{order_id}</b>\n"
            f"👤 Клиент: @{user.username} (ID: {user.id})\n"
            f"🕒 {timestamp}\n\n"
            f"{cart_text}\n"
            f"💰 <b>Итого: {total_price}₽</b>"
        )
        await bot.send_message(ADMIN_ID, admin_text, parse_mode="HTML", reply_markup=get_admin_kb(order_id, "created"))
        
    except Exception as e:
        logging.error(e)
        await message.answer("Произошла ошибка при обработке заказа.")

# --- ХЕНДЛЕРЫ: ИСТОРИЯ ЗАКАЗОВ ---
@router.message(F.text == "📦 Мои заказы (История)")
async def show_history(message: Message):
    db = load_db()
    user_orders = db["users"].get(str(message.from_user.id), [])
    
    if not user_orders:
        return await message.answer("У вас пока нет заказов.")
        
    text = "📂 <b>История ваших заказов:</b>\n\n"
    status_map = {
        "created": "⏳ Обработка",
        "accepted": "✅ Принят",
        "delivery": "🚚 В пути",
        "done": "📦 Выполнен",
        "cancel": "❌ Отменен"
    }
    
    for oid in user_orders[-5:]: # Последние 5
        order = db["orders"].get(oid)
        if order:
            st = status_map.get(order['status'], order['status'])
            text += f"#{oid} от {order['date']} — <b>{st}</b>\n💰 {order['total']}₽\n\n"
            
    await message.answer(text, parse_mode="HTML")

# --- ХЕНДЛЕРЫ: АДМИН (СМЕНА СТАТУСА) ---
@router.callback_query(F.data.startswith("status_"))
async def change_status(callback: CallbackQuery):
    _, order_id, new_status = callback.data.split("_")
    
    db = load_db()
    if order_id not in db["orders"]:
        return await callback.answer("Заказ не найден", show_alert=True)
        
    db["orders"][order_id]["status"] = new_status
    save_db(db)
    
    order = db["orders"][order_id]
    
    # Обновляем сообщение админа (меняем кнопки)
    try:
        await callback.message.edit_reply_markup(reply_markup=get_admin_kb(order_id, new_status))
    except:
        pass # Кнопки те же
        
    # Уведомляем пользователя
    status_text_map = {
        "accepted": "✅ Ваш заказ принят в работу!",
        "delivery": "🚚 Ваш заказ передан курьеру/в пути!",
        "done": "📦 Заказ выполнен. Спасибо за покупку!",
        "cancel": "❌ Заказ отменен."
    }
    
    user_msg = f"🔔 Статус заказа #{order_id} изменен:\n<b>{status_text_map.get(new_status, new_status)}</b>"
    
    try:
        await bot.send_message(order["user_id"], user_msg, parse_mode="HTML")
    except Exception:
        await callback.answer("Статус изменен, но ЛС пользователя закрыто.")
        
    await callback.answer("Статус обновлен")

# --- ЗАПУСК ---
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())