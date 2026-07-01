import os

# Telegram Bot Token
# Замените на ваш реальный токен бота или задайте переменную окружения BOT_TOKEN
BOT_TOKEN = os.getenv("BOT_TOKEN", "8935882536:AAHQ3Ru5E2KJ_ryNHcje5bDTGJ4Ege1B1M8")

# Список Telegram ID администраторов (целые числа)
# Замените на ваши реальные Telegram ID (например, [123456789, 987654321])
ADMIN_IDS = [123456789]

# Список услуг
# Вы можете свободно менять названия (name) и цены (price) в долларах.
# Поле id должно оставаться уникальной строкой для каждой услуги.
SERVICES = [
    {"id": "service_1", "name": "Услуга 1", "price": 20},
    {"id": "service_2", "name": "Услуга 2", "price": 30},
    {"id": "service_3", "name": "Услуга 3", "price": 40},
    {"id": "service_4", "name": "Услуга 4", "price": 50},
    {"id": "service_5", "name": "Услуга 5", "price": 60},
]

# Строка подключения к PostgreSQL (заполняется из переменной окружения DATABASE_URL)
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/booking_db")

# Настройки рабочего времени
WORKING_HOURS_START = 10  # Начало рабочего дня (10:00)
WORKING_HOURS_END = 20    # Конец рабочего дня (20:00)
BOOKING_STEP_MINUTES = 30 # Шаг записи в минутах
