import os
import logging
import mysql.connector
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from dotenv import load_dotenv

# Завантажуємо змінні середовища
load_dotenv()

# Налаштування логування
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Конфігурація бази даних з змінних середовища
DB_CONFIG = {
    'host': os.getenv('DB_HOST'),
    'user': os.getenv('DB_USER'),
    'password': os.getenv('DB_PASSWORD'),
    'database': os.getenv('DB_NAME'),
    'port': int(os.getenv('DB_PORT', 3306)),
}

# Токен бота
TELEGRAM_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

def get_db_connection():
    """Підключення до бази даних"""
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        return connection
    except Exception as e:
        logger.error(f"Помилка підключення до БД: {e}")
        return None

def get_top_players(limit=10):
    """Отримує топ гравців з бази даних"""
    try:
        connection = get_db_connection()
        if not connection:
            return None
            
        cursor = connection.cursor(dictionary=True)
        
        # Запит до таблиці csstats_players
        query = """
        SELECT nick, frags, deaths, skill 
        FROM csstats_players 
        ORDER BY frags DESC 
        LIMIT %s
        """
        
        cursor.execute(query, (limit,))
        players = cursor.fetchall()
        
        cursor.close()
        connection.close()
        
        return players
    except Exception as e:
        logger.error(f"Помилка отримання даних: {e}")
        return None

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обробник команди /start"""
    welcome_text = """
🤖 Вітаю! Цей бот показує статистику гравців Royal Arena.

Доступні команди:
/stats - Показати ТОП-10 гравців
    """
    await update.message.reply_text(welcome_text)

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обробник команди /stats"""
    try:
        # Відправляємо повідомлення про завантаження
        loading_message = await update.message.reply_text("🔄 Завантажую статистику...")
        
        # Отримуємо дані з бази
        players = get_top_players(10)
        
        if not players:
            await loading_message.delete()
            await update.message.reply_text("❌ Не вдалося отримати дані з бази")
            return
        
        # Форматуємо повідомлення
        message = "🏆 ТОП 10 Royal Arena 🏆\n\n"
        
        for i, player in enumerate(players, 1):
            message += f"{i}. {player['nick']}, {player['frags']} вбивств, {player['deaths']} смертей, {player['skill']} скіл\n"
        
        # Видаляємо повідомлення про завантаження та відправляємо результат
        await loading_message.delete()
        await update.message.reply_text(message)
        
    except Exception as e:
        logger.error(f"Помилка: {e}")
        await update.message.reply_text("❌ Помилка при отриманні статистики")

def main():
    """Запуск бота"""
    if not TELEGRAM_TOKEN:
        print("❌ TELEGRAM_BOT_TOKEN не встановлено в змінних середовища")
        return
    
    # Створюємо додаток
    application = Application.builder().token(TELEGRAM_TOKEN).build()
    
    # Додаємо обробники команд
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("stats", stats))
    
    # Запускаємо бота
    print("🤖 Бот запускається...")
    application.run_polling()

if __name__ == "__main__":
    main()