import unittest
import re
import os
import sqlite3
from datetime import datetime, date, timedelta

# Временный тестовый путь для БД
TEST_DB_PATH = "test_bookings.db"

# Скопируем функции валидации и логики, чтобы протестировать их изолированно
PHONE_REGEX = re.compile(r"^\+?\d{10,15}$")

def validate_date(date_text: str) -> bool:
    try:
        chosen_date = datetime.strptime(date_text, "%d.%m.%Y").date()
        if chosen_date < datetime.now().date():
            return False
        return True
    except ValueError:
        return False

def validate_time(time_text: str, date_str: str, working_start: int, working_end: int) -> bool:
    try:
        chosen_time = datetime.strptime(time_text, "%H:%M").time()
        combined_dt = datetime.strptime(f"{date_str} {time_text}", "%d.%m.%Y %H:%M")
        
        # Проверка на прошлое
        if combined_dt < datetime.now():
            return False
            
        hour = combined_dt.hour
        minute = combined_dt.minute
        
        # Часы работы
        is_valid_hours = (working_start <= hour < working_end) or (hour == working_end and minute == 0)
        # Шаг 30 минут
        is_valid_step = minute in (0, 30)
        
        return is_valid_hours and is_valid_step
    except ValueError:
        return False

def clean_and_validate_phone(phone_text: str) -> str:
    cleaned = re.sub(r"[\s\-()]", "", phone_text)
    if PHONE_REGEX.match(cleaned):
        return cleaned
    return ""

class TestBookingBot(unittest.TestCase):
    
    def setUp(self):
        # Инициализация тестовой БД
        self.conn = sqlite3.connect(TEST_DB_PATH)
        self.conn.row_factory = sqlite3.Row
        cursor = self.conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER NOT NULL,
                username TEXT,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                service TEXT NOT NULL,
                price INTEGER NOT NULL,
                date TEXT NOT NULL,
                time TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active',
                created_at TEXT NOT NULL
            )
        """)
        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        if os.path.exists(TEST_DB_PATH):
            os.remove(TEST_DB_PATH)

    def test_date_validation(self):
        # Будущая дата (завтра)
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%d.%m.%Y")
        self.assertTrue(validate_date(tomorrow))
        
        # Сегодняшняя дата
        today = datetime.now().strftime("%d.%m.%Y")
        self.assertTrue(validate_date(today))
        
        # Прошедшая дата (вчера)
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%d.%m.%Y")
        self.assertFalse(validate_date(yesterday))
        
        # Неправильный формат
        self.assertFalse(validate_date("2026-07-02"))
        self.assertFalse(validate_date("12/07/2026"))
        self.assertFalse(validate_date("32.12.2026"))

    def test_time_validation(self):
        # Будущая дата
        tomorrow_str = (datetime.now() + timedelta(days=1)).strftime("%d.%m.%Y")
        
        # Правильное время (в рабочие часы с шагом 30 минут)
        self.assertTrue(validate_time("10:00", tomorrow_str, 10, 20))
        self.assertTrue(validate_time("14:30", tomorrow_str, 10, 20))
        self.assertTrue(validate_time("20:00", tomorrow_str, 10, 20))
        
        # Неправильный шаг
        self.assertFalse(validate_time("10:15", tomorrow_str, 10, 20))
        self.assertFalse(validate_time("14:33", tomorrow_str, 10, 20))
        
        # Вне рабочего времени (ночью)
        self.assertFalse(validate_time("09:30", tomorrow_str, 10, 20))
        self.assertFalse(validate_time("20:30", tomorrow_str, 10, 20))
        self.assertFalse(validate_time("23:00", tomorrow_str, 10, 20))
        
        # Время в прошлом (если дата - сегодня, а время уже ушло)
        today_str = datetime.now().strftime("%d.%m.%Y")
        now_dt = datetime.now()
        past_hour_dt = now_dt - timedelta(hours=2)
        past_time_str = past_hour_dt.strftime("%H:%M")
        
        # Проверяем, что прошедшее время на сегодня вернет False
        # (Проверка имеет смысл, только если прошедший час попадает в рабочий интервал)
        if 10 <= past_hour_dt.hour <= 20:
            self.assertFalse(validate_time(past_time_str, today_str, 10, 20))

    def test_phone_validation(self):
        # Корректные номера
        self.assertEqual(clean_and_validate_phone("+79991234567"), "+79991234567")
        self.assertEqual(clean_and_validate_phone("8 (999) 123-45-67"), "89991234567")
        self.assertEqual(clean_and_validate_phone("  +7 999 123 45 67  "), "+79991234567")
        
        # Некорректные номера
        self.assertEqual(clean_and_validate_phone("123"), "")
        self.assertEqual(clean_and_validate_phone("телефон"), "")
        self.assertEqual(clean_and_validate_phone("+7999123abc7"), "")

    def test_db_operations(self):
        cursor = self.conn.cursor()
        
        # 1. Добавление записи
        telegram_id = 99999
        username = "test_user"
        name = "Иван"
        phone = "+79998887766"
        service = "Услуга 1"
        price = 20
        date_str = "12.07.2026"
        time_str = "15:00"
        created_at = "2026-07-02 00:00:00"
        
        cursor.execute("""
            INSERT INTO bookings (telegram_id, username, name, phone, service, price, date, time, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active', ?)
        """, (telegram_id, username, name, phone, service, price, date_str, time_str, created_at))
        self.conn.commit()
        
        # 2. Получение активной записи
        cursor.execute("SELECT * FROM bookings WHERE telegram_id = ? AND status = 'active'", (telegram_id,))
        booking = cursor.fetchone()
        self.assertIsNotNone(booking)
        self.assertEqual(booking['name'], "Иван")
        self.assertEqual(booking['service'], "Услуга 1")
        
        # 3. Проверка занятости слота
        cursor.execute("""
            SELECT id FROM bookings 
            WHERE service = ? AND date = ? AND time = ? AND status = 'active'
        """, (service, date_str, time_str))
        slot = cursor.fetchone()
        self.assertIsNotNone(slot)
        
        # 4. Отмена записи
        cursor.execute("UPDATE bookings SET status = 'cancelled' WHERE telegram_id = ?", (telegram_id,))
        self.conn.commit()
        
        # Проверяем, что запись больше не активна
        cursor.execute("SELECT * FROM bookings WHERE telegram_id = ? AND status = 'active'", (telegram_id,))
        booking_active = cursor.fetchone()
        self.assertIsNone(booking_active)

if __name__ == "__main__":
    unittest.main()
