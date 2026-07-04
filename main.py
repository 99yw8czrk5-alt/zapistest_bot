import os
import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiohttp import web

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

async def handle_health_check(request):
    """Эндпоинт для проверки работоспособности сервиса (health check) Render."""
    return web.Response(text="Bot is running!")

async def start_web_server():
    """Запуск встроенного веб-сервера на порту, указанном Render."""
    app = web.Application()
    app.router.add_get("/", handle_health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    # Render передает порт в переменную окружения PORT
    port = int(os.getenv("PORT", 8080))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info(f"Встроенный веб-сервер успешно запущен на порту {port}")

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
    dp.include_router(admin.router)
    dp.include_router(booking.router)
    dp.include_router(start.router)

    # Регистрация обработчиков жизненного цикла
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    # Запускаем веб-сервер для прохождения проверки Render (Health Check)
    await start_web_server()

    # Запуск polling с удалением конфликтующих вебхуков
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"Произошла непредвиденная ошибка: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Программа завершена.")
