import os
import sqlite3
import psycopg2
import psycopg2.extras
from datetime import datetime
from config import DATABASE_URL

# Проверяем, настроена ли строка подключения к PostgreSQL
IS_POSTGRES = DATABASE_URL.startswith("postgres://") or DATABASE_URL.startswith("postgresql://")

def get_db_connection():
    """Создает соединение с базой данных (PostgreSQL или SQLite)."""
    if IS_POSTGRES:
        # Очищаем URL от параметров запроса (например, ?pgbouncer=true), так как psycopg2 их не поддерживает
        clean_url = DATABASE_URL.split("?")[0]
        return psycopg2.connect(clean_url)
    else:
        # Для локального запуска используем SQLite
        db_path = os.path.join(os.path.dirname(__file__), "bookings.db")
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        return conn

def get_cursor(conn):
    """Возвращает подходящий курсор с поддержкой обращения к колонкам по имени."""
    if IS_POSTGRES:
        return conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    else:
        return conn.cursor()

def format_query(query: str) -> str:
    """Форматирует плейсхолдеры запроса (%s для PostgreSQL, ? для SQLite)."""
    if not IS_POSTGRES:
        return query.replace("%s", "?")
    return query

def init_db():
    """Инициализация базы данных и создание таблиц."""
    conn = get_db_connection()
    cursor = get_cursor(conn)
    
    if IS_POSTGRES:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id SERIAL PRIMARY KEY,
                telegram_id BIGINT NOT NULL,
                username VARCHAR(255),
                name VARCHAR(255) NOT NULL,
                phone VARCHAR(50) NOT NULL,
                service VARCHAR(255) NOT NULL,
                price INTEGER NOT NULL,
                date VARCHAR(20) NOT NULL,
                time VARCHAR(10) NOT NULL,
                status VARCHAR(20) NOT NULL DEFAULT 'active',
                created_at VARCHAR(50) NOT NULL
            )
        """)
    else:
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
        
    conn.commit()
    cursor.close()
    conn.close()

def add_booking(telegram_id: int, username: str, name: str, phone: str, 
                service: str, price: int, date: str, time: str) -> int:
    """Сохранение новой записи в базу данных."""
    conn = get_db_connection()
    cursor = get_cursor(conn)
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    query = """
        INSERT INTO bookings (telegram_id, username, name, phone, service, price, date, time, status, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'active', %s)
    """
    
    if IS_POSTGRES:
        cursor.execute(query + " RETURNING id", (telegram_id, username, name, phone, service, price, date, time, created_at))
        booking_id = cursor.fetchone()[0]
    else:
        cursor.execute(format_query(query), (telegram_id, username, name, phone, service, price, date, time, created_at))
        booking_id = cursor.lastrowid
        
    conn.commit()
    cursor.close()
    conn.close()
    return booking_id

def get_active_booking(telegram_id: int):
    """Получение активной записи пользователя."""
    conn = get_db_connection()
    cursor = get_cursor(conn)
    query = """
        SELECT * FROM bookings 
        WHERE telegram_id = %s AND status = 'active'
        ORDER BY id DESC LIMIT 1
    """
    cursor.execute(format_query(query), (telegram_id,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    return row

def cancel_active_booking(telegram_id: int) -> bool:
    """Отмена активной записи пользователя."""
    conn = get_db_connection()
    cursor = get_cursor(conn)
    
    # Проверяем наличие активной записи
    query_check = """
        SELECT id FROM bookings 
        WHERE telegram_id = %s AND status = 'active'
        ORDER BY id DESC LIMIT 1
    """
    cursor.execute(format_query(query_check), (telegram_id,))
    row = cursor.fetchone()
    if not row:
        cursor.close()
        conn.close()
        return False
    
    booking_id = row['id']
    query_update = """
        UPDATE bookings 
        SET status = 'cancelled' 
        WHERE id = %s
    """
    cursor.execute(format_query(query_update), (booking_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return True

def is_slot_busy(service: str, date: str, time: str) -> bool:
    """Проверка, занято ли время на конкретную услугу."""
    conn = get_db_connection()
    cursor = get_cursor(conn)
    query = """
        SELECT id FROM bookings 
        WHERE service = %s AND date = %s AND time = %s AND status = 'active'
        LIMIT 1
    """
    cursor.execute(format_query(query), (service, date, time))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    return row is not None

def get_all_active_bookings():
    """Получение всех активных записей (для админа)."""
    conn = get_db_connection()
    cursor = get_cursor(conn)
    query = """
        SELECT * FROM bookings 
        WHERE status = 'active'
        ORDER BY date ASC, time ASC
    """
    cursor.execute(format_query(query))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows

def get_bookings_for_today(date_str: str):
    """Получение всех активных записей на сегодня (для админа)."""
    conn = get_db_connection()
    cursor = get_cursor(conn)
    query = """
        SELECT * FROM bookings 
        WHERE date = %s AND status = 'active'
        ORDER BY time ASC
    """
    cursor.execute(format_query(query), (date_str,))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows

def get_cancelled_bookings():
    """Получение всех отмененных записей (для админа)."""
    conn = get_db_connection()
    cursor = get_cursor(conn)
    query = """
        SELECT * FROM bookings 
        WHERE status = 'cancelled'
        ORDER BY date ASC, time ASC
    """
    cursor.execute(format_query(query))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows
