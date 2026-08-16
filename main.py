import asyncio
import sqlite3
import random
import time
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton
)

TOKEN = "8805862162:AAHSxyKt58odzkPArFwPxOyG_IhEMobzsks"

# ⚠️ ВПИШИТЕ СЮДА СВОЙ TELEGRAM ID (число без кавычек)
# Узнать свой ID можно через бота @userinfobot в Telegram
ADMIN_ID =  1222239198

bot = Bot(token=TOKEN)
dp = Dispatcher()

# --- FSM СОСТОЯНИЯ ---
class DepositState(StatesGroup):
    waiting_amount = State()

class BuyRawState(StatesGroup):
    waiting_amount = State()

class CharityState(StatesGroup):
    waiting_amount = State()

# ----------------- БАЗА ДАННЫХ ----------------- #
def init_db():
    conn = sqlite3.connect("game.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            balance INTEGER DEFAULT 1000000,
            bank INTEGER DEFAULT 0,
            district TEXT DEFAULT 'Центр',
            last_work INTEGER DEFAULT 0,
            deposit INTEGER DEFAULT 0,
            donated INTEGER DEFAULT 0
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS business (
            user_id INTEGER PRIMARY KEY,
            type TEXT DEFAULT 'Колбасный завод',
            raw INTEGER DEFAULT 0,
            ready INTEGER DEFAULT 0,
            storage_lvl INTEGER DEFAULT 1,
            profit_lvl INTEGER DEFAULT 1,
            speed_lvl INTEGER DEFAULT 1,
            is_active INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()

def get_user(user_id, username="Игрок"):
    conn = sqlite3.connect("game.db")
    cursor = conn.cursor()
    cursor.execute("SELECT balance, bank, district, last_work, deposit, donated FROM users WHERE user_id = ?", (user_id,))
    user = cursor.fetchone()
    if not user:
        cursor.execute("INSERT INTO users (user_id, username, balance) VALUES (?, ?, 1000000)", (user_id, username))
        conn.commit()
        user = (1000000, 0, 'Центр', 0, 0, 0)
    else:
        cursor.execute("UPDATE users SET username = ? WHERE user_id = ?", (username, user_id))
        conn.commit()
    conn.close()
    return user

def parse_amount(amount_str: str, balance: int = 0) -> int:
    s = str(amount_str).lower().strip()
    if s in ["all", "все", "всё", "вб"]:
        return balance
    mult = 1
    if s.endswith(("k", "к")):
        mult = 1_000
        s = s[:-1]
    elif s.endswith(("m", "м")):
        mult = 1_000_000
        s = s[:-1]
    elif s.endswith(("b", "б")):
        mult = 1_000_000_000
        s = s[:-1]
    try:
        return int(float(s.replace(",", ".")) * mult)
    except:
        return 0

# ----------------- КЛАВИАТУРЫ ----------------- #
main_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="👤 Профиль"), KeyboardButton(text="💰 Деньги")],
        [KeyboardButton(text="🏘 Район"), KeyboardButton(text="👥 Рефералы")],
        [KeyboardButton(text="👕 Одежда"), KeyboardButton(text="ℹ️ т,д")],
        [KeyboardButton(text="🏆 Лидеры")]
    ],
    resize_keyboard=True
)

money_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="💼 Работы"), KeyboardButton(text="🏦 Нычка")],
        [KeyboardButton(text="🏢 Бизнесы"), KeyboardButton(text="📈 Вклады")],
        [KeyboardButton(text="🎰 Казик"), KeyboardButton(text="💸 Перевод")],
        [KeyboardButton(text="❤️ Благотворительность")],
        [KeyboardButton(text="⬅️ Главное меню")]
    ],
    resize_keyboard=True
)

works_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🧹 Убрать двор")],
        [KeyboardButton(text="📦 Доставка")],
        [KeyboardButton(text="🚗 Работать такси")],
        [KeyboardButton(text="🔧 Автомеханик")],
        [KeyboardButton(text="🏭 Управляющий на заводе")],
        [KeyboardButton(text="← К деньгам")]
    ],
    resize_keyboard=True
)

# ----------------- ОБРАБОТЧИКИ МЕНЮ ----------------- #
@dp.message(Command("start"))
@dp.message(F.text == "⬅️ Главное меню")
async def start_cmd(message: types.Message, state: FSMContext):
    await state.clear()
    get_user(message.from_user.id, message.from_user.username or message.from_user.first_name)
    await message.answer("Главное меню рядом.", reply_markup=main_kb)

@dp.message(F.text == "💰 Деньги")
@dp.message(F.text == "← К деньгам")
async def money_menu(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("Тут всё крутится вокруг бабок.", reply_markup=money_kb)

# --- 👤 ПРОФИЛЬ (на "👤 Профиль", "я", "мой профиль", "профиль") ---
@dp.message(F.text == "👤 Профиль")
@dp.message(F.text.lower().in_({"я", "я ", "мой профиль", "профиль"}))
async def profile_handler(message: types.Message):
    user = get_user(message.from_user.id, message.from_user.username or message.from_user.first_name)
    total = user[0] + user[1]
    
    # Метка админа в профиле, если это вы
    admin_tag = "\n👑 Создатель игры" if message.from_user.id == ADMIN_ID else ""

    await message.answer(
        f"👤 o, {message.from_user.first_name} ты тут.{admin_tag}\n"
        f"при себе: {total:,.0f} ₽\n\n".replace(",", " ") +
        f"💵 Баланс: {user[0]:,.0f} ₽\n".replace(",", " ") +
        f"🏦 В заначке: {user[1]:,.0f} ₽\n".replace(",", " ") +
        f"❤️ Пожертвовано: {user[5]:,.0f} ₽\n".replace(",", " ") +
        f"🏘 Район: {user[2]}",
        reply_markup=main_kb,
        parse_mode="Markdown"
    )

# ----------------- 👑 АДМИН-КОМАНДЫ (ВЫДАЧА БАЛАНСА) ----------------- #
@dp.message(F.text.lower().startswith("выдать "))
async def give_money_admin(message: types.Message):
    # Проверка: является ли отправитель создателем
    if message.from_user.id != ADMIN_ID:
        return  # Обычные игроки просто ничего не получат в ответ

    parts = message.text.split()
    target_id = None
    target_name = None
    amt = 0

    # Вариант 1: Ответом на сообщение (выдать 100k)
    if message.reply_to_message:
        target_id = message.reply_to_message.from_user.id
        target_name = message.reply_to_message.from_user.first_name
        amt = parse_amount(parts[1])

    # Вариант 2: По юзернейму (выдать @username 100k)
    elif len(parts) >= 3 and parts[1].startswith("@"):
        target_username = parts[1].replace("@", "")
        amt = parse_amount(parts[2])

        conn = sqlite3.connect("game.db")
        cursor = conn.cursor()
        cursor.execute("SELECT user_id, username FROM users WHERE username = ?", (target_username,))
        target = cursor.fetchone()
        conn.close()

        if not target:
            await message.answer(f"❌ Пользователь @{target_username} не найден в базе данных!")
            return
        
        target_id = target[0]
        target_name = f"@{target[1]}"

    # Вариант 3: Себе любимому (выдать 100k)
    elif len(parts) == 2:
        target_id = message.from_user.id
        target_name = "себе"
        amt = parse_amount(parts[1])

    else:
        await message.answer(
            "👑 Команды выдачи для создателя:\n\n"
            "• выдать 1m — начислить себе 1 000 000 ₽\n"
            "• выдать @username 5m — начислить игроку по логину\n"
            "• выдать 500k (в ответ на сообщение) — начислить игроку",
            parse_mode="Markdown"
        )
        return

    if amt <= 0:
        await message.answer("❌ Укажите корректную сумму!")
        return

    # Начисляем баланс в базе данных
    conn = sqlite3.connect("game.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amt, target_id))
    conn.commit()
    conn.close()
    await message.answer(
        f"👑 Админ-выдача:\n"
        f"Успешно начислено +{amt:,.0f} ₽ игроку {target_name}!".replace(",", " "),
        parse_mode="Markdown"
    )

# ----------------- 🏆 ЛИДЕРЫ (ТОП ИГРОКОВ) ----------------- #
@dp.message(F.text == "🏆 Лидеры")
async def leaders_handler(message: types.Message):
    conn = sqlite3.connect("game.db")
    cursor = conn.cursor()
    cursor.execute("""
        SELECT username, (balance + bank) as total 
        FROM users 
        ORDER BY total DESC 
        LIMIT 10
    """)
    top_users = cursor.fetchall()
    conn.close()

    if not top_users:
        await message.answer("🏆 Список лидеров пока пуст!")
        return

    text = "🏆 ТОП-10 Самых богатых игроков:\n\n"
    medals = ["🥇", "🥈", "🥉"]

    for idx, (username, total) in enumerate(top_users, start=1):
        medal = medals[idx - 1] if idx <= 3 else f"{idx}."
        name = username if username else "Неизвестный"
        text += f"{medal} {name} — {total:,.0f} ₽\n".replace(",", " ")

    await message.answer(text, parse_mode="Markdown")

# ----------------- 💼 РАБОТЫ ----------------- #
@dp.message(F.text == "💼 Работы")
async def works_menu(message: types.Message):
    await message.answer("Выбирай подработку по силам:", reply_markup=works_kb)

@dp.message(F.text.in_({"🧹 Убрать двор", "📦 Доставка", "🚗 Работать такси", "🔧 Автомеханик", "🏭 Управляющий на заводе"}))
async def do_work(message: types.Message):
    user_id = message.from_user.id
    user = get_user(user_id, message.from_user.first_name)
    balance, last_work = user[0], user[3]
    
    current_time = int(time.time())
    cooldown = 180  # 3 минуты
    passed = current_time - last_work
    
    if passed < cooldown:
        left = cooldown - passed
        m, s = left // 60, left % 60
        await message.answer(f"⏳ Рано ещё. Эта работа доступна через {m}м {s}с", parse_mode="Markdown")
    else:
        reward = random.randint(50000, 120000)
        new_balance = balance + reward
        
        conn = sqlite3.connect("game.db")
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET balance = ?, last_work = ? WHERE user_id = ?", (new_balance, current_time, user_id))
        conn.commit()
        conn.close()

        await message.answer(
            f"🔧 Выполнил работу: {message.text}\n\n"
            f"💰 Получено: +{reward:,.0f} ₽".replace(",", " "),
            parse_mode="Markdown"
        )

# ----------------- 🏦 НЫЧКА ----------------- #
@dp.message(F.text == "🏦 Нычка")
async def bank_handler(message: types.Message):
    user = get_user(message.from_user.id, message.from_user.first_name)
    balance, bank = user[0], user[1]
    
    inline_bank = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Положить 50 000₽", callback_data="put_50000"), InlineKeyboardButton(text="Положить 100 000₽", callback_data="put_100000")],
        [InlineKeyboardButton(text="Снять 50 000₽", callback_data="take_50000"), InlineKeyboardButton(text="Снять 100 000₽", callback_data="take_100000")],
        [InlineKeyboardButton(text="← К деньгам", callback_data="to_money_menu")]
    ])
    
    await message.answer(
        f"🏦 ЗАНИЧКА / НЫЧКА\n\n"
        f"💵 На руках: {balance:,.0f} ₽\n".replace(",", " ") +
        f"🏦 В тайнике: {bank:,.0f} ₽\n\n".replace(",", " ") +
        "Деньги лежат надежно.",
        reply_markup=inline_bank,
        parse_mode="Markdown"
    )

@dp.callback_query(F.data.startswith(("put_", "take_")))
async def process_bank_action(callback: types.CallbackQuery):
    action, amount = callback.data.split("_")
    amount = int(amount)
    user_id = callback.from_user.id
    user = get_user(user_id, callback.from_user.first_name)
    balance, bank = user[0], user[1]
    conn = sqlite3.connect("game.db")
    cursor = conn.cursor()
    if action == "put":
        if balance >= amount:
            cursor.execute("UPDATE users SET balance = balance - ?, bank = bank + ? WHERE user_id = ?", (amount, amount, user_id))
            conn.commit()
            await callback.answer(f"Спрятал {amount:,.0f} ₽".replace(",", " "))
        else:
            await callback.answer("Не хватает налички!", show_alert=True)
    elif action == "take":
        if bank >= amount:
            cursor.execute("UPDATE users SET balance = balance + ?, bank = bank - ? WHERE user_id = ?", (amount, amount, user_id))
            conn.commit()
            await callback.answer(f"Забрал {amount:,.0f} ₽".replace(",", " "))
        else:
            await callback.answer("В нычке нет столько!", show_alert=True)
    conn.close()

# ----------------- 🏢 БИЗНЕСЫ ----------------- #
def get_biz_info(user_id):
    conn = sqlite3.connect("game.db")
    cursor = conn.cursor()
    cursor.execute("SELECT user_id, type, raw, ready, storage_lvl, profit_lvl, speed_lvl, is_active FROM business WHERE user_id = ?", (user_id,))
    biz = cursor.fetchone()
    conn.close()
    return biz

async def show_business_dashboard(message_or_call, user_id):
    biz = get_biz_info(user_id)
    raw, ready, st_lvl, pr_lvl, sp_lvl = biz[2], biz[3], biz[4], biz[5], biz[6]
    
    max_storage = 100000 + (st_lvl - 1) * 50000
    sell_price = 150000 + (pr_lvl - 1) * 5000
    profit = sell_price - 100000
    speed_sec = max(1, 10 - sp_lvl)

    text = (
        f"🏭 Колбасный завод\n\n"
        f"📦 Сырья на складе: {raw:,.0f} / {max_storage:,.0f} шт.\n"
        f"🛒 Выставлено на продажу: {ready:,.0f} шт.\n\n"
        f"💸 Закупка сырья: 100 000 ₽ / шт.\n"
        f"💰 Продажа готовой продукции: {sell_price:,.0f} ₽ / шт.\n"
        f"📈 Чистая прибыль: {profit:,.0f} ₽ / шт.\n\n"
        f"⚡️ Скорость продажи: 1 шт. / {speed_sec} сек.\n"
        f"⚙️ Улучшения: склад ур.{st_lvl} • прибыль ур.{pr_lvl} • скорость ур.{sp_lvl}"
    ).replace(",", " ")

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🛒 Купить сырьё (100k ₽/шт)", callback_data="biz_buy_raw")],
        [InlineKeyboardButton(text="📦 Выставить всё сырьё на продажу", callback_data="biz_sell_ready")],
        [InlineKeyboardButton(text="⚡️ Улучшения завода", callback_data="biz_upgrades")],
        [InlineKeyboardButton(text="🏛 Продать бизнес за 250 000 ₽", callback_data="biz_sell")],
        [InlineKeyboardButton(text="🔄 Обновить", callback_data="biz_refresh")],
        [InlineKeyboardButton(text="← К деньгам", callback_data="to_money_menu")]
    ])

    if isinstance(message_or_call, types.CallbackQuery):
        await message_or_call.message.edit_text(text, reply_markup=kb, parse_mode="Markdown")
    else:
        await message_or_call.answer(text, reply_markup=kb, parse_mode="Markdown")

@dp.message(F.text == "🏢 Бизнесы")
async def business_menu_handler(message: types.Message):
    biz = get_biz_info(message.from_user.id)
    if not biz:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🏭 Купить Колбасный завод — 500 000 ₽", callback_data="buy_biz_confirm")]
        ])
        await message.answer("У вас нет бизнеса. Желаете приобрести?", reply_markup=kb)
    else:
        await show_business_dashboard(message, message.from_user.id)

@dp.callback_query(F.data == "buy_biz_confirm")
async def buy_biz_confirm(call: types.CallbackQuery):
    user_id = call.from_user.id
    user = get_user(user_id, call.from_user.first_name)
    if user[0] < 500000:
        await call.answer("❌ Не хватает денег (нужно 500 000 ₽)!", show_alert=True)
        return

    conn = sqlite3.connect("game.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET balance = balance - 500000 WHERE user_id = ?", (user_id,))
    cursor.execute("INSERT OR REPLACE INTO business (user_id, raw, ready) VALUES (?, 0, 0)", (user_id,))
    conn.commit()
    conn.close()
    await call.answer("🎉 Вы успешно купили Колбасный завод!")
    await show_business_dashboard(call, user_id)

@dp.callback_query(F.data == "biz_refresh")
async def biz_refresh(call: types.CallbackQuery):
    await call.answer("Информация обновлена!")
    await show_business_dashboard(call, call.from_user.id)

@dp.callback_query(F.data == "biz_sell")
async def biz_sell(call: types.CallbackQuery):
    user_id = call.from_user.id
    conn = sqlite3.connect("game.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM business WHERE user_id = ?", (user_id,))
    cursor.execute("UPDATE users SET balance = balance + 250000 WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

    await call.answer("Завод продан обратно за 250 000 ₽!", show_alert=True)
    await call.message.edit_text("🏛 Вы успешно продали свой Колбасный завод за 250 000 ₽.")

@dp.callback_query(F.data == "biz_sell_ready")
async def biz_sell_ready_handler(call: types.CallbackQuery):
    user_id = call.from_user.id
    biz = get_biz_info(user_id)
    if not biz or biz[2] <= 0:
        await call.answer("❌ На складе нет сырья для выставления на продажу!", show_alert=True)
        return

    raw_amount = biz[2]
    conn = sqlite3.connect("game.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE business SET raw = 0, ready = ready + ? WHERE user_id = ?", (raw_amount, user_id))
    conn.commit()
    conn.close()

    await call.answer(f"✅ Выставили {raw_amount:,.0f} шт. сырья на продажу по 150 000 ₽/шт.!".replace(",", " "), show_alert=True)
    await show_business_dashboard(call, user_id)

# --- Покупка сырья ---
@dp.callback_query(F.data == "biz_buy_raw")
async def biz_buy_raw_start(call: types.CallbackQuery, state: FSMContext):
    biz = get_biz_info(call.from_user.id)
    st_lvl = biz[4]
    max_storage = 100000 + (st_lvl - 1) * 50000
    free_space = max_storage - biz[2]

    if free_space <= 0:
        await call.answer("❌ Склад полностью заполнен!", show_alert=True)
        return

    await state.set_state(BuyRawState.waiting_amount)
    await call.message.answer(
        f"🛒 Введите количество сырья для закупки (от 1 до {free_space:,.0f}):\n"
        f"Стоимость за 1 сырьё = 100 000 ₽".replace(",", " ")
    )

@dp.message(BuyRawState.waiting_amount)
async def biz_buy_raw_finish(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    biz = get_biz_info(user_id)
    user = get_user(user_id, message.from_user.first_name)

    st_lvl = biz[4]
    max_storage = 100000 + (st_lvl - 1) * 50000
    free_space = max_storage - biz[2]

    amount = parse_amount(message.text, free_space)

    if amount <= 0 or amount > free_space:
        await message.answer(f"❌ Неверное количество! Можно купить от 1 до {free_space:,.0f} шт.".replace(",", " "))
        await state.clear()
        return

    cost = amount * 100000
    if user[0] < cost:
        await message.answer(f"❌ Недостаточно средств! Нужно: {cost:,.0f} ₽".replace(",", " "))
        await state.clear()
        return

    conn = sqlite3.connect("game.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ?", (cost, user_id))
    cursor.execute("UPDATE business SET raw = raw + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()

    await state.clear()
    await message.answer(f"✅ Успешно закуплено {amount:,.0f} шт. сырья за {cost:,.0f} ₽!".replace(",", " "))
    await show_business_dashboard(message, user_id)

# --- Улучшения бизнеса ---
@dp.callback_query(F.data == "biz_upgrades")
async def biz_upgrades(call: types.CallbackQuery):
    biz = get_biz_info(call.from_user.id)
    st_lvl, pr_lvl, sp_lvl = biz[4], biz[5], biz[6]

    cost_sp = 100000 + (sp_lvl - 1) * 50000
    cost_st = 200000 + (st_lvl - 1) * 100000
    cost_pr = 300000 + (pr_lvl - 1) * 150000
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"⚡️ Скорость (Ур.{sp_lvl+1}) — {cost_sp:,.0f}₽".replace(",", " "), callback_data="up_speed")],
        [InlineKeyboardButton(text=f"📦 Склад +50k (Ур.{st_lvl+1}) — {cost_st:,.0f}₽".replace(",", " "), callback_data="up_storage")],
        [InlineKeyboardButton(text=f"📈 Прибыль +5k (Ур.{pr_lvl+1}) — {cost_pr:,.0f}₽".replace(",", " "), callback_data="up_profit")],
        [InlineKeyboardButton(text="← К бизнесу", callback_data="biz_back")]
    ])
    await call.message.edit_text("⚡️ Улучшения бизнеса\n\nВыберите прокачку по возрастанию:", reply_markup=kb, parse_mode="Markdown")

@dp.callback_query(F.data.startswith("up_"))
async def process_upgrade(call: types.CallbackQuery):
    up_type = call.data.replace("up_", "")
    user_id = call.from_user.id
    biz = get_biz_info(user_id)
    user = get_user(user_id, call.from_user.first_name)
    
    st_lvl, pr_lvl, sp_lvl = biz[4], biz[5], biz[6]

    if up_type == "speed":
        cost = 100000 + (sp_lvl - 1) * 50000
        sql = "UPDATE business SET speed_lvl = speed_lvl + 1 WHERE user_id = ?"
    elif up_type == "storage":
        cost = 200000 + (st_lvl - 1) * 100000
        sql = "UPDATE business SET storage_lvl = storage_lvl + 1 WHERE user_id = ?"
    elif up_type == "profit":
        cost = 300000 + (pr_lvl - 1) * 150000
        sql = "UPDATE business SET profit_lvl = profit_lvl + 1 WHERE user_id = ?"

    if user[0] < cost:
        await call.answer("❌ Не хватает денег на это улучшение!", show_alert=True)
        return

    conn = sqlite3.connect("game.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ?", (cost, user_id))
    cursor.execute(sql, (user_id,))
    conn.commit()
    conn.close()

    await call.answer("🎉 Улучшение успешно приобретено!")
    await biz_upgrades(call)

@dp.callback_query(F.data == "biz_back")
async def biz_back_call(call: types.CallbackQuery):
    await show_business_dashboard(call, call.from_user.id)

# ----------------- 🎰 ИГРОВАЯ (РУЛЕТКА) ----------------- #
RED_NUMS = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}
R1, R2, R3 = {1,4,7,10,13,16,19,22,25,28,31,34}, {2,5,8,11,14,17,20,23,26,29,32,35}, {3,6,9,12,15,18,21,24,27,30,33,36}

@dp.message(F.text == "🎰 Казик")
async def casino_info(message: types.Message):
    text = (
        "🎲 Рулетка\n\n"
        "Используй: рул <ставка> <сумма>\n\n"
        "Варианты ставок:\n"
        "🔴 кра / красное — x2\n"
        "⚫️ чер / черное — x2\n"
        "🟢 зеро — x36\n"
        "⚖️ чет / нечет — x2\n"
        "🔹 мал (1-18) / бол (19-36) — x2\n"
        "1️⃣ ряд 1 | 2️⃣ ряд 2 | 3️⃣ ряд 3 — x3\n\n"
        "💡 *Примеры:*\nрул ряд 1 10k | рул кра 1000 | рул бол все"
    )
    await message.answer(text, parse_mode="Markdown")

@dp.message(F.text.lower().startswith("рул "))
async def roulette_play(message: types.Message):
    user_id = message.from_user.id
    parts = message.text.strip().split()
    user = get_user(user_id, message.from_user.first_name)
    balance = user[0]

    if len(parts) < 3:
        await message.answer("❌ Формат: рул <ставка> <сумма>", parse_mode="Markdown")
        return

    st_type = parts[1].lower()
    if st_type == "ряд":
        st_type = f"ряд_{parts[2]}"
        raw_amt = parts[3]
    else:
        raw_amt = parts[2]

    bet = parse_amount(raw_amt, balance)
    if bet <= 0 or bet > balance:
        await message.answer("❌ Недостаточно средств или неверная сумма!")
        return

    num = random.randint(0, 36)
    
    if num == 0:
        circle = "🟢"
    elif num in RED_NUMS:
        circle = "🔴"
    else:
        circle = "⬛️"

    won, mult = False, 0

    if st_type in ["кра", "красное"] and num in RED_NUMS: won, mult = True, 2
    elif st_type in ["чер", "черное", "чёрное"] and num not in RED_NUMS and num != 0: won, mult = True, 2
    elif st_type in ["чет", "чёт"] and num != 0 and num % 2 == 0: won, mult = True, 2
    elif st_type in ["нечет", "нечёт"] and num % 2 != 0: won, mult = True, 2
    elif st_type in ["мал", "маленькое"] and 1 <= num <= 18: won, mult = True, 2
    elif st_type in ["бол", "большое"] and 19 <= num <= 36: won, mult = True, 2
    elif st_type == "ряд_1" and num in R1: won, mult = True, 3
    elif st_type == "ряд_2" and num in R2: won, mult = True, 3
    elif st_type == "ряд_3" and num in R3: won, mult = True, 3
    elif st_type == "зеро" and num == 0: won, mult = True, 36

    conn = sqlite3.connect("game.db")
    cursor = conn.cursor()
    if won:
        win_val = bet * (mult - 1)
        cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (win_val, user_id))
        ans = f"🎲 Выпало {num} {circle}\n🎉 Победа! +{bet*mult:,.0f} ₽".replace(",", " ")
    else:
        cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ?", (bet, user_id))
        ans = f"🎲 Выпало {num} {circle}\n💥 Проигрыш!\n-{bet:,.0f} ₽".replace(",", " ")
    conn.commit()
    conn.close()
    await message.answer(ans, parse_mode="Markdown")

# ----------------- ❤️ БЛАГОТВОРИТЕЛЬНОСТЬ ----------------- #
@dp.message(F.text == "❤️ Благотворительность")
async def charity_start(message: types.Message, state: FSMContext):
    user = get_user(message.from_user.id, message.from_user.first_name)
    await state.set_state(CharityState.waiting_amount)
    await message.answer(
        f"❤️ Благотворительность\n\n"
        f"Вы пожертвовали за всё время: {user[5]:,.0f} ₽\n"
        f"Введите сумму, которую хотите пожертвовать (например: 10k, 100000, все):".replace(",", " "),
        parse_mode="Markdown"
    )

@dp.message(CharityState.waiting_amount)
async def charity_finish(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    user = get_user(user_id, message.from_user.first_name)
    amt = parse_amount(message.text, user[0])

    if amt <= 0 or amt > user[0]:
        await message.answer("❌ Недостаточно средств или неверная сумма!")
        await state.clear()
        return

    conn = sqlite3.connect("game.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET balance = balance - ?, donated = donated + ? WHERE user_id = ?", (amt, amt, user_id))
    conn.commit()
    conn.close()

    await state.clear()
    await message.answer(f"❤️ Огромное спасибо! Вы пожертвовали {amt:,.0f} ₽ на благотворительность!".replace(",", " "))

# ----------------- 📈 ВКЛАДЫ И ПЕРЕВОДЫ ----------------- #
@dp.message(F.text == "📈 Вклады")
async def deposit_menu(message: types.Message):
    user = get_user(message.from_user.id, message.from_user.first_name)
    dep_val = user[4]
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Вложить", callback_data="dep_add")],
        [InlineKeyboardButton(text="← К деньгам", callback_data="to_money_menu")]
    ])
    await message.answer(
        f"📈 Вклады\n\nКаждый час вклад приносит +2% дохода.\n\n"
        f"Вложено: {dep_val:,.0f} ₽\n".replace(",", " ") +
        f"Статус: {'Работает' if dep_val > 0 else 'Пусто'}",
        reply_markup=kb, parse_mode="Markdown"
    )

@dp.callback_query(F.data == "dep_add")
async def dep_add_start(call: types.CallbackQuery, state: FSMContext):
    await state.set_state(DepositState.waiting_amount)
    await call.message.answer("Введите сумму для вклада (например: 100k, 1m, все):")

@dp.message(DepositState.waiting_amount)
async def dep_add_finish(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    user = get_user(user_id, message.from_user.first_name)
    amt = parse_amount(message.text, user[0])

    if amt <= 0 or amt > user[0]:
        await message.answer("❌ Ошибка суммы или недостаточно средств!")
        await state.clear()
        return

    conn = sqlite3.connect("game.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET balance = balance - ?, deposit = deposit + ? WHERE user_id = ?", (amt, amt, user_id))
    conn.commit()
    conn.close()

    await state.clear()
    await message.answer(f"📈 Успешно вложено: {amt:,.0f} ₽!".replace(",", " "))
@dp.message(F.text == "💸 Перевод")
async def transfer_info(message: types.Message):
    await message.answer("👥 Перевод\n\nИспользуй:\nпер @user 10k\nили ответь человеку сообщением:\nпер 10k", parse_mode="Markdown")

@dp.message(F.text.lower().startswith("пер "))
async def make_transfer(message: types.Message):
    parts = message.text.split()
    sender_id = message.from_user.id
    sender = get_user(sender_id, message.from_user.first_name)
    
    if len(parts) < 2: return

    if message.reply_to_message:
        target_username = message.reply_to_message.from_user.username
        amt_str = parts[1]
    elif len(parts) >= 3:
        target_username = parts[1].replace("@", "")
        amt_str = parts[2]
    else:
        await message.answer("❌ Укажите получателя!")
        return

    amt = parse_amount(amt_str, sender[0])
    if amt <= 0 or amt > sender[0]:
        await message.answer("❌ Ошибка суммы перевода!")
        return

    conn = sqlite3.connect("game.db")
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM users WHERE username = ?", (target_username,))
    target = cursor.fetchone()

    if not target:
        await message.answer("Пользователь не найден.")
        conn.close()
        return

    cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ?", (amt, sender_id))
    cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amt, target[0]))
    conn.commit()
    conn.close()
    await message.answer(f"✅ Успешно переведено {amt:,.0f} ₽ пользователю @{target_username}!".replace(",", " "))

@dp.callback_query(F.data == "to_money_menu")
async def back_to_money_call(call: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await money_menu(call.message, state)

# --- АВТОМАТИЧЕСКАЯ ПРОДАЖА ПРОДУКЦИИ ---
async def auto_sell_loop():
    while True:
        await asyncio.sleep(2)
        try:
            conn = sqlite3.connect("game.db")
            cursor = conn.cursor()
            cursor.execute("SELECT user_id, ready, profit_lvl FROM business WHERE ready > 0")
            businesses = cursor.fetchall()
            for b in businesses:
                u_id, ready_count, pr_lvl = b[0], b[1], b[2]
                sell_amount = min(ready_count, 100)
                earned = sell_amount * (150000 + (pr_lvl - 1) * 5000)
                
                cursor.execute("UPDATE business SET ready = ready - ? WHERE user_id = ?", (sell_amount, u_id))
                cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (earned, u_id))
            conn.commit()
            conn.close()
        except Exception:
            pass

# ----------------- ЗАПУСК ----------------- #
async def main():
    init_db()
    asyncio.create_task(auto_sell_loop())
    print("Бот успешно запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
