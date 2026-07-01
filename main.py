import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN
import database
from scheduler import scheduler, restore_reminders_on_startup
from handlers import start, booking, admin

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

async def on_startup(bot: Bot):
    """Действия при запуске бота."""
    logger.info("Запуск бота и инициализация базы данных...")
    database.init_db()
    
    logger.info("Запуск планировщика задач...")
    scheduler.start()
    
    logger.info("Восстановление активных напоминаний...")
    await restore_reminders_on_startup(bot)
    
    logger.info("Бот успешно запущен и готов к работе!")

async def on_shutdown(bot: Bot):
    """Действия при остановке бота."""
    logger.info("Остановка планировщика задач...")
    scheduler.shutdown()
    logger.info("Бот остановлен.")

async def main():
    # Проверка токена
    if BOT_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN_HERE" or not BOT_TOKEN:
        logger.error("КРИТИЧЕСКАЯ ОШИБКА: Пожалуйста, укажите ваш BOT_TOKEN в файле config.py!")
        return

    # Инициализация бота и диспетчера
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    # Регистрация роутеров
    dp.include_router(start.router)
    dp.include_router(booking.router)
    dp.include_router(admin.router)

    # Регистрация обработчиков жизненного цикла
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    # Запуск polling
    try:
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"Произошла непредвиденная ошибка: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Программа завершена.")
