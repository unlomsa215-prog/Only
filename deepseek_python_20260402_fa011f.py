import telebot
import sqlite3
import time
import logging
from telebot import types
from telebot import apihelper

# ---------------------------- НАСТРОЙКИ ПРОКСИ (при необходимости) -----------------------------
# apihelper.proxy = {'https': 'socks5://user:pass@host:port'}  # или HTTP
# apihelper.REQUEST_TIMEOUT = 60  # глобальный таймаут

# ---------------------------- КОНФИГУРАЦИЯ -----------------------------
TOKEN = "8798619167:AAFC6oFAX8T6e4Dj0XFoGRPZauMWM46zwM0"
ADMIN_PASSWORD = "1388019284"
OWNER_USERNAME = "kyniks_my"
WITHDRAW_CONTACT = "kyniks_my"

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Инициализация бота с проверкой токена
try:
    bot = telebot.TeleBot(TOKEN)
    bot_info = bot.get_me()
    BOT_USERNAME = bot_info.username
    logger.info(f"Бот запущен: @{BOT_USERNAME}")
except Exception as e:
    logger.error(f"Ошибка при инициализации бота: {e}")
    exit(1)

# Устанавливаем таймаут для запросов к Telegram API
apihelper.REQUEST_TIMEOUT = 60

# ---------------------------- БАЗА ДАННЫХ ----------------------------
def init_db():
    conn = sqlite3.connect('bot_data.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (user_id INTEGER PRIMARY KEY,
                  username TEXT,
                  first_name TEXT,
                  coins INTEGER DEFAULT 0,
                  last_bonus_time INTEGER DEFAULT 0,
                  last_daily_time INTEGER DEFAULT 0,
                  registered_at INTEGER DEFAULT 0)''')
    c.execute('''CREATE TABLE IF NOT EXISTS complaints
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  player_name TEXT,
                  reason TEXT,
                  status TEXT DEFAULT 'pending',
                  created_at INTEGER)''')
    c.execute('''CREATE TABLE IF NOT EXISTS deputy_apps
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  reason TEXT,
                  status TEXT DEFAULT 'pending',
                  created_at INTEGER)''')
    c.execute('''CREATE TABLE IF NOT EXISTS promo_codes
                 (code TEXT PRIMARY KEY,
                  amount INTEGER,
                  created_by INTEGER,
                  used_by INTEGER DEFAULT NULL)''')
    c.execute('''CREATE TABLE IF NOT EXISTS transfers
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  from_user INTEGER,
                  to_user INTEGER,
                  amount INTEGER,
                  timestamp INTEGER)''')
    conn.commit()
    conn.close()

init_db()

# ---------------------------- ФУНКЦИИ РАБОТЫ С БД ----------------------------
def get_user(user_id, username=None, first_name=None):
    """Получить пользователя, создать если нет."""
    conn = sqlite3.connect('bot_data.db')
    c = conn.cursor()
    try:
        c.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        user = c.fetchone()
        if user is None:
            now = int(time.time())
            c.execute("INSERT INTO users (user_id, username, first_name, coins, registered_at) VALUES (?, ?, ?, ?, ?)",
                      (user_id, username, first_name, 1000000, now))
            conn.commit()
            return {'user_id': user_id, 'username': username, 'first_name': first_name, 'coins': 1000000,
                    'last_bonus_time': 0, 'last_daily_time': 0, 'registered_at': now}
        else:
            # Обновляем username/first_name, если они изменились
            if username and user[1] != username:
                c.execute("UPDATE users SET username = ? WHERE user_id = ?", (username, user_id))
            if first_name and user[2] != first_name:
                c.execute("UPDATE users SET first_name = ? WHERE user_id = ?", (first_name, user_id))
            conn.commit()
            return {'user_id': user[0], 'username': user[1], 'first_name': user[2], 'coins': user[3],
                    'last_bonus_time': user[4], 'last_daily_time': user[5], 'registered_at': user[6]}
    finally:
        conn.close()

def update_coins(user_id, delta):
    """Увеличить/уменьшить монеты."""
    conn = sqlite3.connect('bot_data.db')
    try:
        c = conn.cursor()
        c.execute("UPDATE users SET coins = coins + ? WHERE user_id = ?", (delta, user_id))
        conn.commit()
    finally:
        conn.close()

def set_coins(user_id, amount):
    """Установить точное количество монет."""
    conn = sqlite3.connect('bot_data.db')
    try:
        c = conn.cursor()
        c.execute("UPDATE users SET coins = ? WHERE user_id = ?", (amount, user_id))
        conn.commit()
    finally:
        conn.close()

def add_complaint(user_id, player_name, reason):
    conn = sqlite3.connect('bot_data.db')
    try:
        c = conn.cursor()
        c.execute("INSERT INTO complaints (user_id, player_name, reason, created_at) VALUES (?, ?, ?, ?)",
                  (user_id, player_name, reason, int(time.time())))
        conn.commit()
    finally:
        conn.close()

def get_pending_complaints():
    conn = sqlite3.connect('bot_data.db')
    try:
        c = conn.cursor()
        c.execute("SELECT id, user_id, player_name, reason, created_at FROM complaints WHERE status = 'pending'")
        rows = c.fetchall()
        return rows
    finally:
        conn.close()

def approve_complaint(complaint_id):
    conn = sqlite3.connect('bot_data.db')
    try:
        c = conn.cursor()
        c.execute("UPDATE complaints SET status = 'approved' WHERE id = ?", (complaint_id,))
        conn.commit()
    finally:
        conn.close()

def reject_complaint(complaint_id):
    conn = sqlite3.connect('bot_data.db')
    try:
        c = conn.cursor()
        c.execute("UPDATE complaints SET status = 'rejected' WHERE id = ?", (complaint_id,))
        conn.commit()
    finally:
        conn.close()

def add_deputy_app(user_id, reason):
    conn = sqlite3.connect('bot_data.db')
    try:
        c = conn.cursor()
        c.execute("INSERT INTO deputy_apps (user_id, reason, created_at) VALUES (?, ?, ?)",
                  (user_id, reason, int(time.time())))
        conn.commit()
    finally:
        conn.close()

def get_pending_deputy_apps():
    conn = sqlite3.connect('bot_data.db')
    try:
        c = conn.cursor()
        c.execute("SELECT id, user_id, reason, created_at FROM deputy_apps WHERE status = 'pending'")
        rows = c.fetchall()
        return rows
    finally:
        conn.close()

def approve_deputy_app(app_id):
    conn = sqlite3.connect('bot_data.db')
    try:
        c = conn.cursor()
        c.execute("UPDATE deputy_apps SET status = 'approved' WHERE id = ?", (app_id,))
        conn.commit()
    finally:
        conn.close()

def reject_deputy_app(app_id):
    conn = sqlite3.connect('bot_data.db')
    try:
        c = conn.cursor()
        c.execute("UPDATE deputy_apps SET status = 'rejected' WHERE id = ?", (app_id,))
        conn.commit()
    finally:
        conn.close()

def create_promo_code(code, amount, admin_id):
    conn = sqlite3.connect('bot_data.db')
    try:
        c = conn.cursor()
        c.execute("INSERT INTO promo_codes (code, amount, created_by) VALUES (?, ?, ?)",
                  (code, amount, admin_id))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def redeem_promo_code(code, user_id):
    conn = sqlite3.connect('bot_data.db')
    try:
        c = conn.cursor()
        c.execute("SELECT amount, used_by FROM promo_codes WHERE code = ?", (code,))
        row = c.fetchone()
        if row and row[1] is None:
            amount = row[0]
            c.execute("UPDATE promo_codes SET used_by = ? WHERE code = ?", (user_id, code))
            update_coins(user_id, amount)
            conn.commit()
            return amount
        return None
    finally:
        conn.close()

def get_bonus(user_id):
    """Бонус 2.5M раз в 24 часа."""
    get_user(user_id)  # гарантия существования
    conn = sqlite3.connect('bot_data.db')
    try:
        c = conn.cursor()
        c.execute("SELECT last_bonus_time FROM users WHERE user_id = ?", (user_id,))
        row = c.fetchone()
        if not row:
            return False, "ошибка"
        last = row[0]
        now = int(time.time())
        if now - last >= 86400:
            c.execute("UPDATE users SET coins = coins + 2500000, last_bonus_time = ? WHERE user_id = ?",
                      (now, user_id))
            conn.commit()
            return True
        else:
            remaining = 86400 - (now - last)
            hours = remaining // 3600
            minutes = (remaining % 3600) // 60
            return False, f"{hours} ч {minutes} мин"
    finally:
        conn.close()

def get_daily(user_id):
    """Ежедневная награда 100k."""
    get_user(user_id)
    conn = sqlite3.connect('bot_data.db')
    try:
        c = conn.cursor()
        c.execute("SELECT last_daily_time FROM users WHERE user_id = ?", (user_id,))
        row = c.fetchone()
        if not row:
            return False, "ошибка"
        last = row[0]
        now = int(time.time())
        if now - last >= 86400:
            c.execute("UPDATE users SET coins = coins + 100000, last_daily_time = ? WHERE user_id = ?",
                      (now, user_id))
            conn.commit()
            return True
        else:
            remaining = 86400 - (now - last)
            hours = remaining // 3600
            minutes = (remaining % 3600) // 60
            return False, f"{hours} ч {minutes} мин"
    finally:
        conn.close()

def get_leaderboard(limit=10):
    conn = sqlite3.connect('bot_data.db')
    try:
        c = conn.cursor()
        c.execute("SELECT user_id, username, first_name, coins FROM users ORDER BY coins DESC LIMIT ?", (limit,))
        rows = c.fetchall()
        return rows
    finally:
        conn.close()

# ---------- ПЕРЕВОДЫ И ПРОФИЛЬ ----------
def transfer_coins(from_user_id, to_identifier, amount):
    """
    Переводит монеты от from_user_id пользователю, идентифицированному по username или user_id.
    Возвращает (success, message, to_user_id).
    """
    if amount <= 0:
        return False, "❌ Сумма должна быть положительной.", None

    from_user = get_user(from_user_id)
    if from_user['coins'] < amount:
        return False, "❌ Недостаточно средств.", None

    conn = sqlite3.connect('bot_data.db')
    try:
        c = conn.cursor()
        # Ищем получателя
        if str(to_identifier).isdigit():
            to_user_id = int(to_identifier)
            c.execute("SELECT user_id FROM users WHERE user_id = ?", (to_user_id,))
            row = c.fetchone()
            if not row:
                return False, "❌ Пользователь не найден.", None
        else:
            username = to_identifier.lstrip('@')
            c.execute("SELECT user_id FROM users WHERE username = ?", (username,))
            row = c.fetchone()
            if not row:
                return False, "❌ Пользователь не найден.", None
            to_user_id = row[0]

        if to_user_id == from_user_id:
            return False, "❌ Нельзя перевести монеты самому себе.", None

        # Выполняем перевод в транзакции
        c.execute("UPDATE users SET coins = coins - ? WHERE user_id = ?", (amount, from_user_id))
        c.execute("UPDATE users SET coins = coins + ? WHERE user_id = ?", (amount, to_user_id))
        c.execute("INSERT INTO transfers (from_user, to_user, amount, timestamp) VALUES (?, ?, ?, ?)",
                  (from_user_id, to_user_id, amount, int(time.time())))
        conn.commit()

        # Уведомление получателю
        try:
            bot.send_message(to_user_id,
                             f"💸 Вы получили перевод **{amount} ₽** от @{from_user['username'] or from_user['first_name'] or str(from_user_id)}.",
                             parse_mode="Markdown")
        except Exception:
            pass  # Если не можем отправить уведомление – не страшно

        # Формируем сообщение для отправителя
        if not str(to_identifier).isdigit():
            display = f"@{username}"
        else:
            to_user_data = get_user(to_user_id)
            display = f"@{to_user_data['username']}" if to_user_data['username'] else str(to_user_id)
        return True, f"✅ Перевод **{amount} ₽** пользователю {display} выполнен.", to_user_id

    except Exception as e:
        conn.rollback()
        logger.error(f"Ошибка перевода: {e}")
        return False, "❌ Ошибка при переводе. Попробуйте позже.", None
    finally:
        conn.close()

def get_rank(coins):
    """Определяет звание по количеству монет."""
    if coins < 100000:
        return "🪖 Новобранец"
    elif coins < 500000:
        return "⚔️ Боец"
    elif coins < 2000000:
        return "🏅 Ветеран"
    elif coins < 5000000:
        return "🌟 Легенда"
    else:
        return "👑 Элита"

def get_user_profile(user_id):
    user = get_user(user_id)
    conn = sqlite3.connect('bot_data.db')
    try:
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM transfers WHERE from_user = ?", (user_id,))
        sent = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM transfers WHERE to_user = ?", (user_id,))
        received = c.fetchone()[0]
    finally:
        conn.close()

    rank = get_rank(user['coins'])
    reg_time = time.strftime("%d.%m.%Y %H:%M", time.localtime(user['registered_at']))
    return {
        'username': user['username'],
        'first_name': user['first_name'],
        'coins': user['coins'],
        'rank': rank,
        'registered_at': reg_time,
        'sent_transfers': sent,
        'received_transfers': received
    }

def get_transfer_history(user_id, limit=5):
    conn = sqlite3.connect('bot_data.db')
    try:
        c = conn.cursor()
        c.execute('''
            SELECT from_user, to_user, amount, timestamp 
            FROM transfers 
            WHERE from_user = ? OR to_user = ?
            ORDER BY timestamp DESC LIMIT ?
        ''', (user_id, user_id, limit))
        rows = c.fetchall()
        return rows
    finally:
        conn.close()

# ---------------------------- АДМИН-СЕССИИ -----------------------------
admin_sessions = {}  # user_id: bool

# ---------------------------- КЛАВИАТУРЫ ---------------------------------
def main_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn1 = types.InlineKeyboardButton("💰 Баланс", callback_data="balance")
    btn2 = types.InlineKeyboardButton("📝 Пожаловаться", callback_data="complain")
    btn3 = types.InlineKeyboardButton("👔 Заявка на зам.владельца", callback_data="deputy")
    btn4 = types.InlineKeyboardButton("🎁 Бонус", callback_data="bonus")
    btn5 = types.InlineKeyboardButton("🎫 Ежедневная награда", callback_data="daily")
    btn6 = types.InlineKeyboardButton("💸 Вывод", callback_data="withdraw")
    btn7 = types.InlineKeyboardButton("🏆 Топ игроков", callback_data="leaderboard")
    btn8 = types.InlineKeyboardButton("📊 Профиль", callback_data="profile")
    btn9 = types.InlineKeyboardButton("💸 Перевод", callback_data="transfer")
    btn10 = types.InlineKeyboardButton("📜 Правила", callback_data="rules")
    btn11 = types.InlineKeyboardButton("❓ Помощь", callback_data="help")
    markup.add(btn1, btn2, btn3, btn4, btn5, btn6, btn7, btn8, btn9, btn10, btn11)
    return markup

def admin_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn1 = types.InlineKeyboardButton("📋 Жалобы (ожидают)", callback_data="admin_complaints")
    btn2 = types.InlineKeyboardButton("👔 Заявки на зам.владельца", callback_data="admin_deputies")
    btn3 = types.InlineKeyboardButton("💰 Выдать валюту", callback_data="admin_issue")
    btn4 = types.InlineKeyboardButton("🎫 Создать промокод", callback_data="admin_create_promo")
    btn5 = types.InlineKeyboardButton("👥 Топ игроков по монетам", callback_data="admin_users")
    btn6 = types.InlineKeyboardButton("🔙 Выйти", callback_data="admin_exit")
    markup.add(btn1, btn2, btn3, btn4, btn5, btn6)
    return markup

# ---------------------------- ОБРАБОТЧИКИ КОМАНД ------------------------------
@bot.message_handler(commands=['start'])
def start(message):
    user = get_user(message.from_user.id, message.from_user.username, message.from_user.first_name)
    bot.send_message(message.chat.id,
                     f"🌟 **Добро пожаловать в BORZOV Squad Bot!** 🌟\n\n"
                     f"Ваш баланс: **{user['coins']} ₽**\n"
                     f"Используйте меню для навигации.",
                     parse_mode="Markdown", reply_markup=main_menu())

@bot.message_handler(commands=['help'])
def help_command(message):
    text = (
        "📌 **Список команд:**\n"
        "/start — Главное меню\n"
        "/balance — Проверить баланс\n"
        "/bonus — Получить бонус (раз в 24ч)\n"
        "/daily — Ежедневная награда\n"
        "/leaderboard — Топ игроков\n"
        "/redeem [код] — Активировать промокод\n"
        "/transfer [@username или id] [сумма] — Перевести монеты\n"
        "/profile — Мой профиль\n"
        "/rules — Правила семьи\n"
        "/admin — Вход в админ-панель (требуется пароль)\n\n"
        "💡 Если у вас возникли вопросы, пишите @kyniks_my."
    )
    bot.send_message(message.chat.id, text, parse_mode="Markdown")

@bot.message_handler(commands=['rules'])
def rules_command(message):
    rules_text = (
        "📜 **Правила семьи BORZOV Squad:**\n\n"
        "1. Уважайте друг друга. Оскорбления и токсичность запрещены.\n"
        "2. Запрещено использование читов и нечестных методов получения монет.\n"
        "3. Вывод средств осуществляется ежедневно через @kyniks_my.\n"
        "4. Промокоды действительны один раз на пользователя.\n"
        "5. Администрация оставляет за собой право изменять правила.\n"
        "6. По всем вопросам обращайтесь к владельцу: @kyniks_my.\n\n"
        "Нарушение правил может привести к блокировке аккаунта."
    )
    bot.send_message(message.chat.id, rules_text, parse_mode="Markdown")

@bot.message_handler(commands=['balance'])
def balance(message):
    user = get_user(message.from_user.id)
    bot.send_message(message.chat.id, f"💰 Ваш баланс: **{user['coins']} ₽**", parse_mode="Markdown")

@bot.message_handler(commands=['bonus'])
def bonus_command(message):
    result = get_bonus(message.from_user.id)
    if result is True:
        bot.send_message(message.chat.id, "🎉 Поздравляем! Вы получили бонус **2,500,000 ₽**!",
                         parse_mode="Markdown")
    else:
        _, remaining = result
        bot.send_message(message.chat.id, f"⏳ Бонус можно получить через **{remaining}**.", parse_mode="Markdown")

@bot.message_handler(commands=['daily'])
def daily_command(message):
    result = get_daily(message.from_user.id)
    if result is True:
        bot.send_message(message.chat.id, "🎁 Ежедневная награда получена! **+100,000 ₽**.",
                         parse_mode="Markdown")
    else:
        _, remaining = result
        bot.send_message(message.chat.id, f"⏳ Следующая награда через **{remaining}**.", parse_mode="Markdown")

@bot.message_handler(commands=['leaderboard'])
def leaderboard_command(message):
    top = get_leaderboard()
    text = "🏆 **Топ игроков по монетам:**\n\n"
    for i, (uid, uname, fname, coins) in enumerate(top, 1):
        if uname:
            name = f"@{uname}"
        else:
            name = fname or str(uid)
        text += f"{i}. {name} — **{coins} ₽**\n"
    bot.send_message(message.chat.id, text, parse_mode="Markdown")

@bot.message_handler(commands=['redeem'])
def redeem(message):
    args = message.text.split()
    if len(args) != 2:
        bot.reply_to(message, "❌ Использование: /redeem **КОД**", parse_mode="Markdown")
        return
    code = args[1].strip()
    amount = redeem_promo_code(code, message.from_user.id)
    if amount:
        bot.reply_to(message, f"✅ Промокод активирован! Вы получили **{amount} ₽**.", parse_mode="Markdown")
    else:
        bot.reply_to(message, "❌ Неверный или уже использованный промокод.", parse_mode="Markdown")

@bot.message_handler(commands=['transfer'])
def transfer_command(message):
    args = message.text.split()
    if len(args) != 3:
        bot.reply_to(message, "❌ Использование: /transfer **@username** **сумма**\n"
                              "или /transfer **user_id** **сумма**", parse_mode="Markdown")
        return
    identifier = args[1]
    try:
        amount = int(args[2])
    except ValueError:
        bot.reply_to(message, "❌ Сумма должна быть числом.", parse_mode="Markdown")
        return
    success, msg, _ = transfer_coins(message.from_user.id, identifier, amount)
    bot.reply_to(message, msg, parse_mode="Markdown")

@bot.message_handler(commands=['profile'])
def profile_command(message):
    profile = get_user_profile(message.from_user.id)
    name = f"@{profile['username']}" if profile['username'] else profile['first_name'] or str(message.from_user.id)
    text = (
        f"📊 **Профиль {name}**\n\n"
        f"💰 Баланс: **{profile['coins']} ₽**\n"
        f"🏅 Звание: **{profile['rank']}**\n"
        f"📅 Регистрация: **{profile['registered_at']}**\n"
        f"📤 Отправлено переводов: **{profile['sent_transfers']}**\n"
        f"📥 Получено переводов: **{profile['received_transfers']}**"
    )
    bot.send_message(message.chat.id, text, parse_mode="Markdown")

# Админ-вход
@bot.message_handler(commands=['admin'])
def admin_entry(message):
    bot.send_message(message.chat.id, "🔐 Введите пароль для доступа к админ-панели:")
    bot.register_next_step_handler(message, check_admin_password)

def check_admin_password(message):
    if message.text == ADMIN_PASSWORD:
        admin_sessions[message.from_user.id] = True
        bot.send_message(message.chat.id, "✅ Доступ разрешён.", reply_markup=admin_menu())
    else:
        bot.send_message(message.chat.id, "❌ Неверный пароль. Доступ запрещён.")

# ---------------------------- ОБРАБОТЧИКИ CALLBACK ------------------------------
@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    user_id = call.from_user.id
    data = call.data

    # Главное меню
    if data == "balance":
        user = get_user(user_id)
        bot.answer_callback_query(call.id)
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id,
                              text=f"💰 Ваш баланс: **{user['coins']} ₽**", parse_mode="Markdown",
                              reply_markup=main_menu())
    elif data == "complain":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(call.message.chat.id, "📝 Введите **никнейм игрока** из семьи BORZOV Squad, на которого хотите пожаловаться:", parse_mode="Markdown")
        bot.register_next_step_handler(msg, process_complain_name, call.message)
    elif data == "deputy":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(call.message.chat.id, "👔 Напишите **причину** подачи заявки на пост заместителя владельца:", parse_mode="Markdown")
        bot.register_next_step_handler(msg, process_deputy_reason, call.message)
    elif data == "bonus":
        result = get_bonus(user_id)
        if result is True:
            bot.answer_callback_query(call.id, "🎉 Бонус получен! +2,500,000 ₽", show_alert=True)
            bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id,
                                  text="🎉 Бонус начислен! Используйте меню.", reply_markup=main_menu())
        else:
            _, remaining = result
            bot.answer_callback_query(call.id, f"⏳ Бонус через {remaining}", show_alert=True)
    elif data == "daily":
        result = get_daily(user_id)
        if result is True:
            bot.answer_callback_query(call.id, "🎁 Ежедневная награда получена! +100,000 ₽", show_alert=True)
            bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id,
                                  text="🎁 Награда начислена! Используйте меню.", reply_markup=main_menu())
        else:
            _, remaining = result
            bot.answer_callback_query(call.id, f"⏳ Следующая награда через {remaining}", show_alert=True)
    elif data == "withdraw":
        bot.answer_callback_query(call.id)
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id,
                              text=f"💸 Чтобы вывести средства, напишите в личные сообщения @{WITHDRAW_CONTACT}.\n"
                                   f"Укажите ваш ник и сумму. Вывод производится ежедневно.",
                              reply_markup=main_menu())
    elif data == "leaderboard":
        top = get_leaderboard()
        text = "🏆 **Топ игроков по монетам:**\n\n"
        for i, (uid, uname, fname, coins) in enumerate(top, 1):
            if uname:
                name = f"@{uname}"
            else:
                name = fname or str(uid)
            text += f"{i}. {name} — **{coins} ₽**\n"
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id,
                              text=text, parse_mode="Markdown", reply_markup=main_menu())
    elif data == "profile":
        profile = get_user_profile(user_id)
        name = f"@{profile['username']}" if profile['username'] else profile['first_name'] or str(user_id)
        text = (
            f"📊 **Профиль {name}**\n\n"
            f"💰 Баланс: **{profile['coins']} ₽**\n"
            f"🏅 Звание: **{profile['rank']}**\n"
            f"📅 Регистрация: **{profile['registered_at']}**\n"
            f"📤 Отправлено переводов: **{profile['sent_transfers']}**\n"
            f"📥 Получено переводов: **{profile['received_transfers']}**"
        )
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id,
                              text=text, parse_mode="Markdown", reply_markup=main_menu())
        bot.answer_callback_query(call.id)
    elif data == "transfer":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(call.message.chat.id, "💸 Введите **@username** или **ID** получателя и **сумму** через пробел.\nПример: `@kyniks_my 50000`", parse_mode="Markdown")
        bot.register_next_step_handler(msg, process_transfer_step, call.message)
    elif data == "rules":
        rules_text = (
            "📜 **Правила семьи BORZOV Squad:**\n\n"
            "1. Уважайте друг друга. Оскорбления и токсичность запрещены.\n"
            "2. Запрещено использование читов и нечестных методов получения монет.\n"
            "3. Вывод средств осуществляется ежедневно через @kyniks_my.\n"
            "4. Промокоды действительны один раз на пользователя.\n"
            "5. Администрация оставляет за собой право изменять правила.\n"
            "6. По всем вопросам обращайтесь к владельцу: @kyniks_my.\n\n"
            "Нарушение правил может привести к блокировке аккаунта."
        )
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id,
                              text=rules_text, parse_mode="Markdown", reply_markup=main_menu())
        bot.answer_callback_query(call.id)
    elif data == "help":
        help_text = (
            "📌 **Список команд:**\n"
            "/start — Главное меню\n"
            "/balance — Проверить баланс\n"
            "/bonus — Получить бонус (раз в 24ч)\n"
            "/daily — Ежедневная награда\n"
            "/leaderboard — Топ игроков\n"
            "/redeem [код] — Активировать промокод\n"
            "/transfer [@username или id] [сумма] — Перевести монеты\n"
            "/profile — Мой профиль\n"
            "/rules — Правила семьи\n"
            "/admin — Вход в админ-панель (требуется пароль)\n\n"
            "💡 Если у вас возникли вопросы, пишите @kyniks_my."
        )
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id,
                              text=help_text, parse_mode="Markdown", reply_markup=main_menu())
        bot.answer_callback_query(call.id)

    # Админ-панель
    elif data.startswith("admin_"):
        if user_id not in admin_sessions:
            bot.answer_callback_query(call.id, "❌ Вы не авторизованы в админ-панели. Используйте /admin", show_alert=True)
            return

        if data == "admin_complaints":
            complaints = get_pending_complaints()
            if not complaints:
                bot.answer_callback_query(call.id, "Нет ожидающих жалоб.")
                return
            for comp in complaints:
                comp_id, uid, pname, reason, _ = comp
                user_info = get_user(uid)
                username = user_info.get('username') or str(uid)
                text = f"**Жалоба #{comp_id}**\nОт: @{username}\nИгрок: {pname}\nПричина: {reason}"
                markup = types.InlineKeyboardMarkup()
                markup.add(types.InlineKeyboardButton("✅ Одобрить", callback_data=f"approve_complaint_{comp_id}"),
                           types.InlineKeyboardButton("❌ Отклонить", callback_data=f"reject_complaint_{comp_id}"))
                bot.send_message(call.message.chat.id, text, parse_mode="Markdown", reply_markup=markup)
            bot.answer_callback_query(call.id)

        elif data == "admin_deputies":
            apps = get_pending_deputy_apps()
            if not apps:
                bot.answer_callback_query(call.id, "Нет ожидающих заявок.")
                return
            for app in apps:
                app_id, uid, reason, _ = app
                user_info = get_user(uid)
                username = user_info.get('username') or str(uid)
                text = f"**Заявка на зам.владельца #{app_id}**\nОт: @{username}\nПричина: {reason}"
                markup = types.InlineKeyboardMarkup()
                markup.add(types.InlineKeyboardButton("✅ Одобрить", callback_data=f"approve_deputy_{app_id}"),
                           types.InlineKeyboardButton("❌ Отклонить", callback_data=f"reject_deputy_{app_id}"))
                bot.send_message(call.message.chat.id, text, parse_mode="Markdown", reply_markup=markup)
            bot.answer_callback_query(call.id)

        elif data == "admin_issue":
            bot.answer_callback_query(call.id)
            msg = bot.send_message(call.message.chat.id, "Введите **user_id** или **username** игрока и сумму через пробел.\nПример: `123456789 50000`", parse_mode="Markdown")
            bot.register_next_step_handler(msg, process_issue_currency, user_id, call.message)

        elif data == "admin_create_promo":
            bot.answer_callback_query(call.id)
            msg = bot.send_message(call.message.chat.id, "Введите **код промокода** и **сумму** через пробел.\nПример: `SUMMER1000 10000`", parse_mode="Markdown")
            bot.register_next_step_handler(msg, process_create_promo, user_id, call.message)

        elif data == "admin_users":
            conn = sqlite3.connect('bot_data.db')
            try:
                c = conn.cursor()
                c.execute("SELECT user_id, username, first_name, coins FROM users ORDER BY coins DESC LIMIT 20")
                users = c.fetchall()
            finally:
                conn.close()
            text = "🏆 **Топ 20 игроков по монетам:**\n\n"
            for uid, uname, fname, coins in users:
                if uname:
                    name = f"@{uname}"
                else:
                    name = fname or str(uid)
                text += f"ID: {uid} | {name} — **{coins} ₽**\n"
            bot.send_message(call.message.chat.id, text, parse_mode="Markdown")
            bot.answer_callback_query(call.id)

        elif data == "admin_exit":
            if user_id in admin_sessions:
                del admin_sessions[user_id]
            bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id,
                                  text="Вы вышли из админ-панели.", reply_markup=main_menu())
            bot.answer_callback_query(call.id)

    # Одобрение/отклонение жалоб и заявок
    elif data.startswith("approve_complaint_"):
        comp_id = int(data.split("_")[2])
        approve_complaint(comp_id)
        bot.answer_callback_query(call.id, "Жалоба одобрена.")
        bot.edit_message_reply_markup(chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=None)
    elif data.startswith("reject_complaint_"):
        comp_id = int(data.split("_")[2])
        reject_complaint(comp_id)
        bot.answer_callback_query(call.id, "Жалоба отклонена.")
        bot.edit_message_reply_markup(chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=None)
    elif data.startswith("approve_deputy_"):
        app_id = int(data.split("_")[2])
        approve_deputy_app(app_id)
        bot.answer_callback_query(call.id, "Заявка одобрена.")
        bot.edit_message_reply_markup(chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=None)
    elif data.startswith("reject_deputy_"):
        app_id = int(data.split("_")[2])
        reject_deputy_app(app_id)
        bot.answer_callback_query(call.id, "Заявка отклонена.")
        bot.edit_message_reply_markup(chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=None)

# ---------------------------- ШАГОВЫЕ ОБРАБОТЧИКИ ----------------------------
def process_complain_name(message, original_msg):
    player_name = message.text
    msg2 = bot.send_message(message.chat.id, "📝 Напишите **причину** жалобы:", parse_mode="Markdown")
    bot.register_next_step_handler(msg2, process_complain_reason, player_name, original_msg)

def process_complain_reason(message, player_name, original_msg):
    reason = message.text
    add_complaint(message.from_user.id, player_name, reason)
    bot.send_message(message.chat.id, "✅ Жалоба отправлена на рассмотрение администрации.")
    bot.edit_message_text(chat_id=original_msg.chat.id, message_id=original_msg.message_id,
                          text="📝 Жалоба отправлена", reply_markup=main_menu())

def process_deputy_reason(message, original_msg):
    reason = message.text
    add_deputy_app(message.from_user.id, reason)
    bot.send_message(message.chat.id, "✅ Заявка на пост заместителя отправлена.")
    bot.edit_message_text(chat_id=original_msg.chat.id, message_id=original_msg.message_id,
                          text="👔 Заявка отправлена", reply_markup=main_menu())

def process_issue_currency(message, admin_id, admin_msg):
    # Проверяем, что команду отдал именно тот админ, который нажал кнопку
    if message.from_user.id != admin_id:
        bot.send_message(message.chat.id, "❌ Эта операция доступна только администратору, который её инициировал.")
        return
    try:
        parts = message.text.split()
        if len(parts) != 2:
            raise ValueError
        target = parts[0]
        amount = int(parts[1])
        if amount <= 0:
            bot.send_message(message.chat.id, "❌ Сумма должна быть положительной.", parse_mode="Markdown")
            return

        if target.isdigit():
            user_id = int(target)
            user = get_user(user_id)  # создаст, если нет
            update_coins(user_id, amount)
            bot.send_message(message.chat.id, f"✅ Пользователю {user_id} начислено **{amount} ₽**.", parse_mode="Markdown")
        else:
            target = target.lstrip('@')
            conn = sqlite3.connect('bot_data.db')
            try:
                c = conn.cursor()
                c.execute("SELECT user_id FROM users WHERE username = ?", (target,))
                row = c.fetchone()
            finally:
                conn.close()
            if row:
                user_id = row[0]
                update_coins(user_id, amount)
                bot.send_message(message.chat.id, f"✅ Пользователю @{target} начислено **{amount} ₽**.", parse_mode="Markdown")
            else:
                bot.send_message(message.chat.id, "❌ Пользователь не найден.")
    except ValueError:
        bot.send_message(message.chat.id, "❌ Неверный формат. Используйте: **user_id сумма** или **@username сумма**", parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Ошибка при выдаче валюты: {e}")
        bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")
    finally:
        # Убираем сообщение с кнопкой выдачи
        try:
            bot.edit_message_text(chat_id=admin_msg.chat.id, message_id=admin_msg.message_id,
                                  text="💰 Операция завершена", reply_markup=main_menu())
        except Exception:
            pass

def process_create_promo(message, admin_id, admin_msg):
    if message.from_user.id != admin_id:
        bot.send_message(message.chat.id, "❌ Эта операция доступна только администратору, который её инициировал.")
        return
    try:
        parts = message.text.split()
        if len(parts) != 2:
            raise ValueError
        code = parts[0].upper()
        amount = int(parts[1])
        if amount <= 0:
            bot.send_message(message.chat.id, "❌ Сумма должна быть положительной.", parse_mode="Markdown")
            return
        if create_promo_code(code, amount, admin_id):
            bot.send_message(message.chat.id, f"✅ Промокод `{code}` на **{amount} ₽** создан.", parse_mode="Markdown")
        else:
            bot.send_message(message.chat.id, "❌ Такой код уже существует.")
    except ValueError:
        bot.send_message(message.chat.id, "❌ Неверный формат. Пример: **SUMMER1000 10000**", parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Ошибка при создании промокода: {e}")
        bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")
    finally:
        try:
            bot.edit_message_text(chat_id=admin_msg.chat.id, message_id=admin_msg.message_id,
                                  text="🎫 Операция завершена", reply_markup=main_menu())
        except Exception:
            pass

def process_transfer_step(message, original_msg):
    args = message.text.split()
    if len(args) != 2:
        bot.send_message(message.chat.id, "❌ Неверный формат. Введите **@username** и **сумму** через пробел.", parse_mode="Markdown")
        return
    identifier = args[0]
    try:
        amount = int(args[1])
    except ValueError:
        bot.send_message(message.chat.id, "❌ Сумма должна быть числом.", parse_mode="Markdown")
        return
    success, msg, _ = transfer_coins(message.from_user.id, identifier, amount)
    bot.send_message(message.chat.id, msg, parse_mode="Markdown")
    try:
        bot.edit_message_text(chat_id=original_msg.chat.id, message_id=original_msg.message_id,
                              text="💸 Операция выполнена", reply_markup=main_menu())
    except Exception:
        pass

# ---------------------------- ЗАПУСК БОТА ----------------------------
if __name__ == "__main__":
    logger.info("Бот запущен, начинаем polling...")
    while True:
        try:
            bot.infinity_polling(skip_pending=True, timeout=60, request_timeout=60)
        except Exception as e:
            logger.error(f"Ошибка в polling: {e}")
            time.sleep(15)