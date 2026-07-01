import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import Bot
import database

logger = logging.getLogger(__name__)

# Глобальный объект планировщика
scheduler = AsyncIOScheduler()

async def send_reminder_job(bot: Bot, booking_id: int, service_name: str, booking_time: str, telegram_id: int):
    """Задача планировщика для отправки напоминания."""
    # Получаем актуальное состояние записи из БД
    # Чтобы избежать циклического импорта, обращаемся к database методам
    conn = database.get_db_connection()
    cursor = database.get_cursor(conn)
    cursor.execute(database.format_query("SELECT status FROM bookings WHERE id = %s"), (booking_id,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if row and row['status'] == 'active':
        try:
            # Текст напоминания: "Напоминание: у вас запись на [услуга] сегодня в [время]."
            text = f"Напоминание: у вас запись на {service_name} сегодня в {booking_time}."
            await bot.send_message(chat_id=telegram_id, text=text)
            logger.info(f"Напоминание для записи {booking_id} успешно отправлено пользователю {telegram_id}.")
        except Exception as e:
            logger.error(f"Ошибка при отправке напоминания для записи {booking_id}: {e}")
    else:
        logger.info(f"Напоминание для записи {booking_id} не отправлено, так как запись отменена или не существует.")

def schedule_reminders(bot: Bot, booking_id: int, service_name: str, booking_date: str, booking_time: str, telegram_id: int):
    """Планирует два напоминания для новой записи (за 1 час и за 1 минуту до начала)."""
    try:
        appointment_dt = datetime.strptime(f"{booking_date} {booking_time}", "%d.%m.%Y %H:%M")
    except ValueError as e:
        logger.error(f"Не удалось распарсить дату/время записи {booking_id} для создания напоминаний: {e}")
        return

    now = datetime.now()
    
    # Напоминание за 1 час
    reminder_1h = appointment_dt - timedelta(hours=1)
    if reminder_1h > now:
        job_id = f"reminder_1h_{booking_id}"
        scheduler.add_job(
            send_reminder_job,
            'date',
            run_date=reminder_1h,
            args=[bot, booking_id, service_name, booking_time, telegram_id],
            id=job_id,
            replace_existing=True
        )
        logger.info(f"Запланировано напоминание за 1 час для записи {booking_id} на {reminder_1h}.")

    # Напоминание за 1 минуту
    reminder_1m = appointment_dt - timedelta(minutes=1)
    if reminder_1m > now:
        job_id = f"reminder_1m_{booking_id}"
        scheduler.add_job(
            send_reminder_job,
            'date',
            run_date=reminder_1m,
            args=[bot, booking_id, service_name, booking_time, telegram_id],
            id=job_id,
            replace_existing=True
        )
        logger.info(f"Запланировано напоминание за 1 минуту для записи {booking_id} на {reminder_1m}.")

async def restore_reminders_on_startup(bot: Bot):
    """Восстанавливает напоминания для всех активных записей из БД на старте бота."""
    active_bookings = database.get_all_active_bookings()
    count = 0
    for booking in active_bookings:
        # Проверяем, в будущем ли запись
        try:
            appointment_dt = datetime.strptime(f"{booking['date']} {booking['time']}", "%d.%m.%Y %H:%M")
        except ValueError:
            continue
            
        if appointment_dt > datetime.now():
            schedule_reminders(
                bot=bot,
                booking_id=booking['id'],
                service_name=booking['service'],
                booking_date=booking['date'],
                booking_time=booking['time'],
                telegram_id=booking['telegram_id']
            )
            count += 1
            
    logger.info(f"Восстановлено напоминаний на старте для {count} записей.")
