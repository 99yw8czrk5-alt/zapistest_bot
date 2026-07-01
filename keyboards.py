from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from config import SERVICES

def get_main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Создает главное меню с услугами и кнопками 'Моя запись'/'Отменить запись'."""
    builder = ReplyKeyboardBuilder()
    
    # Добавляем кнопки услуг
    for service in SERVICES:
        button_text = f"{service['name']} — {service['price']} $"
        builder.add(KeyboardButton(text=button_text))
    
    # Делаем сетку для услуг: по одной кнопке в ряд
    builder.adjust(1)
    
    # Добавляем кнопки управления в нижний ряд
    builder.row(
        KeyboardButton(text="Моя запись"),
        KeyboardButton(text="Отменить запись")
    )
    
    return builder.as_markup(resize_keyboard=True, input_field_placeholder="Выберите услугу или действие")

def get_confirmation_keyboard() -> InlineKeyboardMarkup:
    """Создает инлайн-клавиатуру для подтверждения записи."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Подтвердить запись", callback_data="confirm_booking"),
        InlineKeyboardButton(text="✏️ Изменить", callback_data="change_booking"),
        InlineKeyboardButton(text="❌ Отменить", callback_data="cancel_booking_process")
    )
    builder.adjust(1) # Разместим кнопки друг под другом
    return builder.as_markup()

def get_cancel_confirmation_keyboard() -> InlineKeyboardMarkup:
    """Создает инлайн-клавиатуру для подтверждения отмены записи."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🔥 Да, отменить запись", callback_data="cancel_yes"),
        InlineKeyboardButton(text="🔙 Нет, оставить", callback_data="cancel_no")
    )
    builder.adjust(1)
    return builder.as_markup()

def get_admin_keyboard() -> InlineKeyboardMarkup:
    """Создает инлайн-клавиатуру для панели администратора."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📋 Все активные записи", callback_data="admin_all_active"),
        InlineKeyboardButton(text="📅 Записи на сегодня", callback_data="admin_today"),
        InlineKeyboardButton(text="🗑️ Отменённые записи", callback_data="admin_cancelled")
    )
    builder.adjust(1)
    return builder.as_markup()
