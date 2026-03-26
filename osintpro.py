#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
SWILL OSINT PRO BOT v3.0
Админка: @N3ck_mp3 + владелец
Лимиты: 3 запроса/день для обычных, безлимит для админов
"""

import re
import json
import os
import hashlib
from datetime import datetime, date
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

# ============================================
# КОНФИГУРАЦИЯ
# ============================================
TOKEN = "8667680857:AAFi5y8-0Y0-9DuD8afYYDxmOx4qLzaCBIg"  # ВСТАВЬТЕ СВОЙ ТОКЕН

# Администраторы (Telegram ID)
OWNER_ID =  5151852397  # ВСТАВЬТЕ СВОЙ TELEGRAM ID (узнать у @userinfobot)
ADMINS = [OWNER_ID]  # Список ID админов

# Админы по username (будут добавлены при старте)
ADMIN_USERNAMES = ["N3ck_mp3"]  # Сюда добавлен твой друг

# Файлы для хранения данных
USER_LIMITS_FILE = "user_limits.json"
ADMIN_LIST_FILE = "admin_list.json"
USER_STATS_FILE = "user_stats.json"

# Лимит запросов в день для обычных пользователей
DAILY_LIMIT = 3

# ============================================
# ЗАГРУЗКА И СОХРАНЕНИЕ ДАННЫХ
# ============================================

def load_json(filename, default={}):
    """Загрузка данных из JSON файла"""
    if os.path.exists(filename):
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return default
    return default

def save_json(filename, data):
    """Сохранение данных в JSON файл"""
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_user_today_requests(user_id):
    """Получение количества запросов пользователя за сегодня"""
    stats = load_json(USER_STATS_FILE, {})
    user_id_str = str(user_id)
    today = str(date.today())
    
    if user_id_str not in stats:
        stats[user_id_str] = {}
    if today not in stats[user_id_str]:
        stats[user_id_str][today] = 0
    
    return stats[user_id_str][today]

def increment_user_requests(user_id):
    """Увеличить счетчик запросов пользователя"""
    stats = load_json(USER_STATS_FILE, {})
    user_id_str = str(user_id)
    today = str(date.today())
    
    if user_id_str not in stats:
        stats[user_id_str] = {}
    if today not in stats[user_id_str]:
        stats[user_id_str][today] = 0
    
    stats[user_id_str][today] += 1
    save_json(USER_STATS_FILE, stats)

def is_admin(user_id, username=None):
    """Проверка, является ли пользователь администратором"""
    # Проверка по ID
    if user_id in ADMINS:
        return True
    
    # Проверка по username (если передан)
    if username:
        admins_by_username = load_json(ADMIN_LIST_FILE, {})
        if username in admins_by_username.get("usernames", []):
            return True
    
    return False

def add_admin_by_username(username):
    """Добавить администратора по username"""
    admins = load_json(ADMIN_LIST_FILE, {"usernames": []})
    if username not in admins["usernames"]:
        admins["usernames"].append(username)
        save_json(ADMIN_LIST_FILE, admins)
        return True
    return False

def remove_admin_by_username(username):
    """Удалить администратора по username"""
    admins = load_json(ADMIN_LIST_FILE, {"usernames": []})
    if username in admins["usernames"]:
        admins["usernames"].remove(username)
        save_json(ADMIN_LIST_FILE, admins)
        return True
    return False

def get_admin_list():
    """Получить список администраторов"""
    admins_by_id = ADMINS.copy()
    admins_by_username = load_json(ADMIN_LIST_FILE, {"usernames": []})
    return {"ids": admins_by_id, "usernames": admins_by_username["usernames"]}

def can_make_request(user_id, username=None):
    """Проверка, может ли пользователь сделать запрос"""
    if is_admin(user_id, username):
        return True, "admin"
    
    today_requests = get_user_today_requests(user_id)
    if today_requests >= DAILY_LIMIT:
        return False, today_requests
    
    return True, today_requests

# ============================================
# ДАННЫЕ ДЛЯ ПРОБИВА
# ============================================

OPERATORS = {
    '903': 'Билайн', '905': 'МТС', '906': 'Билайн', '909': 'Билайн',
    '910': 'МТС', '915': 'МТС', '916': 'МТС', '917': 'МТС', '919': 'МТС',
    '921': 'МегаФон', '922': 'МегаФон', '923': 'МегаФон', '924': 'МегаФон',
    '925': 'МТС', '926': 'МегаФон', '927': 'МТС', '928': 'МегаФон', '929': 'МТС',
    '930': 'МТС', '931': 'МегаФон', '932': 'Билайн', '933': 'МТС', '934': 'Билайн',
    '936': 'МегаФон', '937': 'Билайн', '938': 'МТС', '939': 'МегаФон'
}

REGIONS = {
    '903': 'Москва', '905': 'Москва', '909': 'Москва', '915': 'Москва',
    '916': 'Москва', '917': 'Москва', '919': 'Москва', '925': 'Москва',
    '926': 'Москва', '929': 'Москва', '921': 'Санкт-Петербург', '922': 'Санкт-Петербург',
    '923': 'Сибирь', '924': 'Дальний Восток', '928': 'Краснодарский край',
    '930': 'Центральный', '931': 'Центральный', '932': 'Ростовская область',
    '933': 'Воронежская область', '934': 'Нижегородская область', '935': 'Ленинградская область',
    '936': 'Московская область', '937': 'Самарская область', '938': 'Калужская область',
    '939': 'Ярославская область'
}

def clean_phone(phone):
    phone = re.sub(r'[^0-9]', '', phone)
    if len(phone) == 10:
        phone = '7' + phone
    if len(phone) == 11:
        phone = '+' + phone
    return phone

def get_phone_info(phone):
    phone_clean = clean_phone(phone)
    code = phone_clean[1:4] if phone_clean.startswith('+') else phone_clean[0:3]
    operator = OPERATORS.get(code, 'Неизвестно')
    region = REGIONS.get(code, 'Неизвестно')
    
    code_int = int(code) if code.isdigit() else 0
    if 900 <= code_int <= 909:
        age = 'более 12 лет'
    elif 910 <= code_int <= 919:
        age = '8-12 лет'
    elif 920 <= code_int <= 929:
        age = '6-8 лет'
    elif 930 <= code_int <= 939:
        age = '4-6 лет'
    else:
        age = 'Неизвестно'
    
    return {'phone': phone_clean, 'operator': operator, 'region': region, 'age': age}

# ============================================
# ФОРМАТИРОВАНИЕ ОТЧЕТОВ
# ============================================

def format_phone_report(info, user_id, username=None):
    phone_display = info['phone']
    phone_clean = phone_display.replace('+', '')
    
    # Определяем, админ ли пользователь
    admin_status = "✅ АДМИН" if is_admin(user_id, username) else "❌ ОБЫЧНЫЙ"
    
    # Подсчет оставшихся запросов
    if not is_admin(user_id, username):
        today_requests = get_user_today_requests(user_id)
        remaining = DAILY_LIMIT - today_requests
        limit_info = f"\n📊 Осталось запросов сегодня: {remaining} из {DAILY_LIMIT}"
    else:
        limit_info = "\n👑 АДМИН - БЕЗЛИМИТНО"
    
    return f"""🔴🔴🔴 SWILL OSINT PRO - ОТЧЕТ ПО НОМЕРУ 🔴🔴🔴

📞 НОМЕР: {phone_display}
📡 ОПЕРАТОР: {info['operator']}
📍 РЕГИОН: {info['region']}
📅 ВОЗРАСТ НОМЕРА: {info['age']}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
👤 ФИО ВЛАДЕЛЬЦА (через @eyeofgod_bot):
Для получения полного ФИО, возраста, адреса, паспорта,
родственников, авто, недвижимости используйте бота:
👉 @eyeofgod_bot

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
👥 ГРУППЫ TELEGRAM:
Для поиска групп, где состоит пользователь:
👉 @tgdb_search_bot (команда /where @{phone_display})

Бесплатный поиск: https://www.google.com/search?q=site:t.me+"{phone_display}"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💬 МЕССЕНДЖЕРЫ:
📱 Telegram: https://t.me/{phone_display}
💬 WhatsApp: https://wa.me/{phone_clean}
📞 Viber: viber://chat?number={phone_clean}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🌐 СОЦИАЛЬНЫЕ СЕТИ:
🎯 VK: https://vk.com/search?c[q]={phone_display}
📘 Facebook: https://www.facebook.com/search/top/?q={phone_display}
📷 Instagram: https://www.instagram.com/explore/tags/{phone_clean}
🐦 Twitter: https://twitter.com/search?q={phone_display}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🗺️ ГЕОЛОКАЦИЯ:
Яндекс Карты: https://yandex.ru/maps/?text={phone_display}
Google Maps: https://www.google.com/maps/search/{phone_display}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🤖 TELEGRAM БОТЫ ДЛЯ ГЛУБОКОГО ПРОБИВА:
🔴 @eyeofgod_bot - ФИО, возраст, адреса, паспорт, родственники
🔴 @PhoneLeaks_bot - Поиск по номеру в базах утечек
🔴 @LeakCheck_bot - Проверка в 10+ млрд записей
🔴 @getcontakt_bot - Данные из GetContact

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🌐 ПРОВЕРКА УТЕЧЕК:
https://haveibeenpwned.com/account/{phone_display}
https://leakcheck.net/search?query={phone_display}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚖️ СУДЕБНЫЕ РЕШЕНИЯ И ДОЛГИ:
ФССП: https://fssp.gov.ru/iss/ip_search/
Судебные решения: https://sudact.ru/search/?search={phone_display}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔍 GOOGLE DORKS:
site:avito.ru "{phone_display}"
site:youla.ru "{phone_display}"
site:hh.ru "{phone_display}"
intext:"{phone_display}" filetype:pdf

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
👑 СТАТУС: {admin_status}{limit_info}
📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""

def format_tg_report(username, user_id, tg_username=None):
    tg_user = username.replace('@', '').strip()
    
    admin_status = "✅ АДМИН" if is_admin(user_id, tg_username) else "❌ ОБЫЧНЫЙ"
    
    if not is_admin(user_id, tg_username):
        today_requests = get_user_today_requests(user_id)
        remaining = DAILY_LIMIT - today_requests
        limit_info = f"\n📊 Осталось запросов сегодня: {remaining} из {DAILY_LIMIT}"
    else:
        limit_info = "\n👑 АДМИН - БЕЗЛИМИТНО"
    
    return f"""🔴🔴🔴 SWILL OSINT PRO - ОТЧЕТ ПО TELEGRAM 🔴🔴🔴

📱 USERNAME: @{tg_user}
🔗 ПРОФИЛЬ: https://t.me/{tg_user}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
👥 ГРУППЫ TELEGRAM ПОЛЬЗОВАТЕЛЯ:
Для поиска групп, где состоит @{tg_user}:
👉 @tgdb_search_bot (команда /where @{tg_user})

Бесплатный поиск: https://www.google.com/search?q=site:t.me+"@{tg_user}"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 СТАТИСТИКА:
TGStat: https://tgstat.ru/channel/@{tg_user}
Telemetr: https://telemetr.me/ru/channel/@{tg_user}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🤖 БОТЫ ДЛЯ ПОЛУЧЕНИЯ ДАННЫХ:
🔴 @userinfobot - ПОЛУЧЕНИЕ ID (перешлите сообщение от @{tg_user})
🔴 @creationdatebot - ДАТА СОЗДАНИЯ
🔴 @SangMataInfo_bot - ИСТОРИЯ ИМЕН
🔴 @tg_dna - ДЕТАЛЬНАЯ ИНФОРМАЦИЯ

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔗 СВЯЗАННЫЕ АККАУНТЫ:
VK: https://vk.com/search?c[q]=@{tg_user}
Twitter: https://twitter.com/search?q={tg_user}
GitHub: https://github.com/search?q={tg_user}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
👑 СТАТУС: {admin_status}{limit_info}
📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""

def format_email_report(email, user_id, username=None):
    admin_status = "✅ АДМИН" if is_admin(user_id, username) else "❌ ОБЫЧНЫЙ"
    
    if not is_admin(user_id, username):
        today_requests = get_user_today_requests(user_id)
        remaining = DAILY_LIMIT - today_requests
        limit_info = f"\n📊 Осталось запросов сегодня: {remaining} из {DAILY_LIMIT}"
    else:
        limit_info = "\n👑 АДМИН - БЕЗЛИМИТНО"
    
    return f"""🔴🔴🔴 SWILL OSINT PRO - ОТЧЕТ ПО EMAIL 🔴🔴🔴

📧 EMAIL: {email}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔓 ПРОВЕРКА УТЕЧЕК:
Have I Been Pwned: https://haveibeenpwned.com/account/{email}
LeakCheck: https://leakcheck.net/search?query={email}
Dehashed: https://dehashed.com/search?query={email}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🤖 TELEGRAM БОТЫ:
@LeakCheck_bot
@breach_directory_bot

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔍 ПОИСК В СОЦСЕТЯХ:
VK: https://vk.com/search?c[q]={email}
LinkedIn: https://www.linkedin.com/search/results/all/?keywords={email}
GitHub: https://github.com/search?q={email}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
👑 СТАТУС: {admin_status}{limit_info}
📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""

# ============================================
# АДМИН-КОМАНДЫ
# ============================================

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Админ-панель"""
    user_id = update.effective_user.id
    username = update.effective_user.username
    
    if not is_admin(user_id, username):
        await update.message.reply_text("❌ У вас нет доступа к админ-панели!")
        return
    
    keyboard = [
        [InlineKeyboardButton("📊 Статистика", callback_data="admin_stats")],
        [InlineKeyboardButton("➕ Добавить админа", callback_data="admin_add")],
        [InlineKeyboardButton("➖ Удалить админа", callback_data="admin_remove")],
        [InlineKeyboardButton("📋 Список админов", callback_data="admin_list")],
        [InlineKeyboardButton("🔄 Сброс лимитов", callback_data="admin_reset")],
        [InlineKeyboardButton("❌ Закрыть", callback_data="admin_close")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "🔴🔴🔴 АДМИН-ПАНЕЛЬ SWILL OSINT PRO 🔴🔴🔴\n\n"
        "Выберите действие:",
        reply_markup=reply_markup
    )

async def admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать статистику"""
    query = update.callback_query
    await query.answer()
    
    stats = load_json(USER_STATS_FILE, {})
    today = str(date.today())
    
    total_users = len(stats)
    total_today = 0
    users_today = 0
    
    for user_id, days in stats.items():
        if today in days:
            total_today += days[today]
            users_today += 1
    
    admins = get_admin_list()
    
    text = f"""🔴 СТАТИСТИКА SWILL OSINT PRO 🔴

📊 ОБЩАЯ СТАТИСТИКА:
• Всего пользователей: {total_users}
• Запросов сегодня: {total_today}
• Пользователей сегодня: {users_today}
• Лимит в день: {DAILY_LIMIT}

👑 АДМИНИСТРАТОРЫ:
• По ID: {len(admins['ids'])} чел.
• По username: {len(admins['usernames'])} чел.
"""
    
    await query.edit_message_text(text)

async def admin_add_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Добавить администратора по username"""
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "🔴 ДОБАВЛЕНИЕ АДМИНИСТРАТОРА 🔴\n\n"
        "Введите username пользователя (без @):\n"
        "Пример: N3ck_mp3\n\n"
        "Для отмены введите /cancel"
    )
    context.user_data['admin_action'] = 'add'

async def admin_remove_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Удалить администратора по username"""
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "🔴 УДАЛЕНИЕ АДМИНИСТРАТОРА 🔴\n\n"
        "Введите username пользователя (без @):\n"
        "Пример: N3ck_mp3\n\n"
        "Для отмены введите /cancel"
    )
    context.user_data['admin_action'] = 'remove'

async def admin_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать список администраторов"""
    query = update.callback_query
    await query.answer()
    
    admins = get_admin_list()
    
    text = "🔴 СПИСОК АДМИНИСТРАТОРОВ 🔴\n\n"
    text += "📌 ПО ID:\n"
    for admin_id in admins['ids']:
        text += f"• {admin_id}\n"
    
    text += "\n📌 ПО USERNAME:\n"
    for username in admins['usernames']:
        text += f"• @{username}\n"
    
    await query.edit_message_text(text)

async def admin_reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Сброс лимитов всех пользователей"""
    query = update.callback_query
    await query.answer()
    
    stats = load_json(USER_STATS_FILE, {})
    today = str(date.today())
    
    # Очищаем статистику за сегодня
    for user_id in stats:
        if today in stats[user_id]:
            stats[user_id][today] = 0
    
    save_json(USER_STATS_FILE, stats)
    
    await query.edit_message_text("✅ Лимиты всех пользователей сброшены!")

async def handle_admin_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка ввода для админ-действий"""
    user_id = update.effective_user.id
    username = update.effective_user.username
    text = update.message.text.strip()
    
    if not is_admin(user_id, username):
        return
    
    action = context.user_data.get('admin_action')
    
    if action == 'add':
        if add_admin_by_username(text):
            await update.message.reply_text(f"✅ Администратор @{text} добавлен!")
        else:
            await update.message.reply_text(f"❌ Администратор @{text} уже существует!")
        context.user_data['admin_action'] = None
    
    elif action == 'remove':
        if remove_admin_by_username(text):
            await update.message.reply_text(f"✅ Администратор @{text} удален!")
        else:
            await update.message.reply_text(f"❌ Администратор @{text} не найден!")
        context.user_data['admin_action'] = None

# ============================================
# ОСНОВНЫЕ КОМАНДЫ
# ============================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Стартовая команда"""
    user_id = update.effective_user.id
    username = update.effective_user.username
    
    # Проверяем, является ли пользователь админом по username
    if username in ADMIN_USERNAMES:
        add_admin_by_username(username)
    
    keyboard = [
        [InlineKeyboardButton("🔍 Пробив по номеру", callback_data="phone")],
        [InlineKeyboardButton("📱 Пробив по Telegram", callback_data="tg")],
        [InlineKeyboardButton("📧 Пробив по Email", callback_data="email")],
        [InlineKeyboardButton("👑 Админ-панель", callback_data="admin")] if is_admin(user_id, username) else [],
        [InlineKeyboardButton("❓ Помощь", callback_data="help")]
    ]
    keyboard = [btn for btn in keyboard if btn]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    admin_status = "👑 ВЫ АДМИНИСТРАТОР! 👑\n" if is_admin(user_id, username) else ""
    
    await update.message.reply_text(
        f"🔴🔴🔴 SWILL OSINT PRO БОТ 🔴🔴🔴\n\n"
        f"{admin_status}"
        f"✅ Мощный OSINT-инструмент\n"
        f"✅ 100+ источников данных\n"
        f"✅ Лимит: {DAILY_LIMIT} запросов/день\n"
        f"✅ Админы имеют безлимит\n\n"
        f"Выберите действие:",
        reply_markup=reply_markup
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Помощь"""
    user_id = update.effective_user.id
    username = update.effective_user.username
    
    help_text = f"""🔴 SWILL OSINT PRO - ПОМОЩЬ 🔴

📌 КОМАНДЫ:
/start - Запуск бота
/help - Эта справка
/phone +79991234567 - Пробив по номеру
/tg username - Пробив по Telegram
/email user@example.com - Пробив по Email

📌 ЛИМИТЫ:
Обычные пользователи: {DAILY_LIMIT} запросов/день
Администраторы: безлимитно

📌 ДЛЯ ГЛУБОКОГО ПРОБИВА:
@eyeofgod_bot - ФИО, возраст, адреса, паспорт
@PhoneLeaks_bot - Утечки по номеру
@tgdb_search_bot - Поиск групп Telegram
@userinfobot - ID Telegram

📌 КАК СТАТЬ АДМИНОМ:
Напишите @N3ck_mp3 или владельцу бота

📞 ПОДДЕРЖКА: @N3ck_mp3"""
    
    if is_admin(user_id, username):
        help_text += "\n\n👑 ВЫ АДМИНИСТРАТОР! Используйте /admin для панели управления"
    
    await update.message.reply_text(help_text)

async def phone_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка номера телефона"""
    user_id = update.effective_user.id
    username = update.effective_user.username
    
    if not context.args:
        await update.message.reply_text("❌ Введите номер!\nПример: /phone +79991234567")
        return
    
    phone = context.args[0]
    
    # Проверка лимита
    can, info = can_make_request(user_id, username)
    if not can:
        await update.message.reply_text(
            f"❌ ЛИМИТ ЗАПРОСОВ ИСЧЕРПАН!\n\n"
            f"Вы использовали {info} из {DAILY_LIMIT} запросов сегодня.\n"
            f"Попробуйте завтра или обратитесь к администратору @N3ck_mp3 для получения безлимита."
        )
        return
    
    msg = await update.message.reply_text("🔍 Обработка...\n⏳ Сбор данных...")
    
    try:
        info = get_phone_info(phone)
        report = format_phone_report(info, user_id, username)
        await msg.edit_text(report)
        increment_user_requests(user_id)
    except Exception as e:
        await msg.edit_text(f"❌ Ошибка: {e}")

async def tg_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка Telegram username"""
    user_id = update.effective_user.id
    username = update.effective_user.username
    
    if not context.args:
        await update.message.reply_text("❌ Введите username!\nПример: /tg durov")
        return
    
    tg_user = context.args[0]
    
    can, info = can_make_request(user_id, username)
    if not can:
        await update.message.reply_text(
            f"❌ ЛИМИТ ЗАПРОСОВ ИСЧЕРПАН!\n\n"
            f"Вы использовали {info} из {DAILY_LIMIT} запросов сегодня.\n"
            f"Попробуйте завтра или обратитесь к администратору @N3ck_mp3 для получения безлимита."
        )
        return
    
    msg = await update.message.reply_text("🔍 Обработка...\n⏳ Сбор данных...")
    
    try:
        report = format_tg_report(tg_user, user_id, username)
        await msg.edit_text(report)
        increment_user_requests(user_id)
    except Exception as e:
        await msg.edit_text(f"❌ Ошибка: {e}")

async def email_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка Email"""
    user_id = update.effective_user.id
    username = update.effective_user.username
    
    if not context.args:
        await update.message.reply_text("❌ Введите email!\nПример: /email user@example.com")
        return
    
    email = context.args[0]
    
    can, info = can_make_request(user_id, username)
    if not can:
        await update.message.reply_text(
            f"❌ ЛИМИТ ЗАПРОСОВ ИСЧЕРПАН!\n\n"
            f"Вы использовали {info} из {DAILY_LIMIT} запросов сегодня.\n"
            f"Попробуйте завтра или обратитесь к администратору @N3ck_mp3 для получения безлимита."
        )
        return
    
    msg = await update.message.reply_text("🔍 Обработка...\n⏳ Сбор данных...")
    
    try:
        report = format_email_report(email, user_id, username)
        await msg.edit_text(report)
        increment_user_requests(user_id)
    except Exception as e:
        await msg.edit_text(f"❌ Ошибка: {e}")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Автоопределение типа данных"""
    user_id = update.effective_user.id
    username = update.effective_user.username
    text = update.message.text.strip()
    
    # Проверка на номер телефона
    phone_match = re.search(r'[\+]?[7-8]?\d{10,11}', text)
    if phone_match and '@' not in text and '.' not in text:
        can, info = can_make_request(user_id, username)
        if not can:
            await update.message.reply_text(
                f"❌ ЛИМИТ ЗАПРОСОВ ИСЧЕРПАН!\n\n"
                f"Вы использовали {info} из {DAILY_LIMIT} запросов сегодня.\n"
                f"Попробуйте завтра или обратитесь к администратору @N3ck_mp3 для получения безлимита."
            )
            return
        
        phone_info = get_phone_info(text)
        await update.message.reply_text(format_phone_report(phone_info, user_id, username))
        increment_user_requests(user_id)
        return
    
    # Проверка на Telegram username
    if text.startswith('@') and len(text) > 1:
        can, info = can_make_request(user_id, username)
        if not can:
            await update.message.reply_text(
                f"❌ ЛИМИТ ЗАПРОСОВ ИСЧЕРПАН!\n\n"
                f"Вы использовали {info} из {DAILY_LIMIT} запросов сегодня.\n"
                f"Попробуйте завтра или обратитесь к администратору @N3ck_mp3 для получения безлимита."
            )
            return
        
        await update.message.reply_text(format_tg_report(text[1:], user_id, username))
        increment_user_requests(user_id)
        return
    
    # Проверка на Email
    email_match = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)
    if email_match:
        can, info = can_make_request(user_id, username)
        if not can:
            await update.message.reply_text(
                f"❌ ЛИМИТ ЗАПРОСОВ ИСЧЕРПАН!\n\n"
                f"Вы использовали {info} из {DAILY_LIMIT} запросов сегодня.\n"
                f"Попробуйте завтра или обратитесь к администратору @N3ck_mp3 для получения безлимита."
            )
            return
        
        await update.message.reply_text(format_email_report(email_match.group(), user_id, username))
        increment_user_requests(user_id)
        return
    
    await update.message.reply_text(
        "❓ Не удалось определить тип данных.\n\n"
        "Используйте команды:\n"
        "/phone +79991234567\n"
        "/tg username\n"
        "/email user@example.com"
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка кнопок"""
    query = update.callback_query
    user_id = update.effective_user.id
    username = update.effective_user.username
    
    await query.answer()
    
    if query.data == "phone":
        await query.edit_message_text("📞 Введите номер в формате:\n\n/phone +79991234567")
    elif query.data == "tg":
        await query.edit_message_text("📱 Введите username в формате:\n\n/tg username")
    elif query.data == "email":
        await query.edit_message_text("📧 Введите email в формате:\n\n/email user@example.com")
    elif query.data == "help":
        await help_command(update, context)
    elif query.data == "admin":
        if is_admin(user_id, username):
            await admin_panel(update, context)
        else:
            await query.edit_message_text("❌ У вас нет доступа к админ-панели!")
    elif query.data == "admin_stats":
        await admin_stats(update, context)
    elif query.data == "admin_add":
        await admin_add_user(update, context)
    elif query.data == "admin_remove":
        await admin_remove_user(update, context)
    elif query.data == "admin_list":
        await admin_list(update, context)
    elif query.data == "admin_reset":
        await admin_reset(update, context)
    elif query.data == "admin_close":
        await query.edit_message_text("🔴 Админ-панель закрыта")

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отмена действия"""
    context.user_data['admin_action'] = None
    await update.message.reply_text("✅ Действие отменено")

# ============================================
# ЗАПУСК БОТА
# ============================================

def main():
    app = Application.builder().token(TOKEN).build()
    
    # Добавляем админов по username при старте
    for admin_name in ADMIN_USERNAMES:
        add_admin_by_username(admin_name)
    
    # Команды
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("phone", phone_command))
    app.add_handler(CommandHandler("tg", tg_command))
    app.add_handler(CommandHandler("email", email_command))
    app.add_handler(CommandHandler("admin", admin_panel))
    app.add_handler(CommandHandler("cancel", cancel))
    
    # Обработчики
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & filters.Regex(r'^[a-zA-Z0-9_]+$'), handle_admin_input))
    
    print("=" * 50)
    print("🤖 SWILL OSINT PRO БОТ ЗАПУЩЕН!")
    print("🔴 Версия: 3.0 PRO (с админкой)")
    print("🔴 Лимит: 3 запроса/день для обычных")
    print("🔴 Админы: @N3ck_mp3 + владелец")
    print("=" * 50)
    
    app.run_polling()

if __name__ == "__main__":
    main()