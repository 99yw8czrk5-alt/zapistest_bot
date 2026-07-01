import re
import logging
from datetime import datetime
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter

import database
from config import SERVICES, WORKING_HOURS_START, WORKING_HOURS_END
from keyboards import get_confirmation_keyboard, get_main_menu_keyboard
from states import BookingStates
from scheduler import schedule_reminders

logger = logging.getLogger(__name__)
router = Router()

# Компилируем регулярное выражение для номера телефона
# Допускает необязательный плюс в начале и от 10 до 15 цифр
PHONE_REGEX = re.compile(r"^\+?\d{10,15}$")

def find_service_by_button_text(text: str):
    """Ищет услугу по тексту кнопки."""
    for service in SERVICES:
        expected_text = f"{service['name']} — {service['price']} $"
        if text == expected_text:
            return service
    return None

@router.message(StateFilter(None), lambda message: find_service_by_button_text(message.text) is not None)
async def start_booking_flow(message: Message, state: FSMContext):
    """Начало процесса записи при выборе услуги из меню."""
    # Проверяем, есть ли уже активная запись у пользователя
    active_booking = database.get_active_booking(message.from_user.id)
    if active_booking:
        await message.answer(
            "⚠️ У вас уже есть одна активная запись. Пожалуйста, отмените её перед созданием новой.",
            reply_markup=get_main_menu_keyboard()
        )
        return

    service = find_service_by_button_text(message.text)
    
    # Сохраняем информацию об услуге во временное состояние
    await state.update_data(
        service_id=service["id"],
        service_name=service["name"],
        price=service["price"]
    )
    
    await state.set_state(BookingStates.waiting_for_date)
    await message.answer(
        f"Вы выбрали услугу: *{service['name']}* за {service['price']} $.\n\n"
        "📅 Пожалуйста, введите дату записи в формате *ДД.ММ.ГГГГ* (например, 12.07.2026):",
        parse_mode="Markdown"
    )

@router.message(BookingStates.waiting_for_date)
async def process_date(message: Message, state: FSMContext):
    """Обработка ввода даты."""
    date_text = message.text.strip()
    
    try:
        # Проверяем формат даты
        chosen_date = datetime.strptime(date_text, "%d.%m.%Y").date()
    except ValueError:
        await message.answer(
            "❌ Неверный формат даты. Пожалуйста, введите дату в формате *ДД.ММ.ГГГГ* (например, 12.07.2026):",
            parse_mode="Markdown"
        )
        return

    # Проверяем, не находится ли дата в прошлом
    today = datetime.now().date()
    if chosen_date < today:
        await message.answer(
            "❌ Вы не можете записаться на прошедшую дату. Пожалуйста, укажите сегодняшнюю или будущую дату:"
        )
        return

    await state.update_data(date=date_text)
    await state.set_state(BookingStates.waiting_for_time)
    await message.answer(
        f"Дата записи: {date_text}\n\n"
        "🕒 Теперь укажите время записи в формате *ЧЧ:ММ* (например, 14:30).\n"
        f"Рабочие часы: с {WORKING_HOURS_START}:00 до {WORKING_HOURS_END}:00 с шагом в 30 минут.",
        parse_mode="Markdown"
    )

@router.message(BookingStates.waiting_for_time)
async def process_time(message: Message, state: FSMContext):
    """Обработка ввода времени с проверками на рабочее время, шаг и занятость."""
    time_text = message.text.strip()
    
    try:
        # Проверяем формат времени
        chosen_time = datetime.strptime(time_text, "%H:%M").time()
    except ValueError:
        await message.answer(
            "❌ Неверный формат времени. Пожалуйста, введите время в формате *ЧЧ:ММ* (например, 14:30):",
            parse_mode="Markdown"
        )
        return

    # Извлекаем дату из состояния
    data = await state.get_data()
    date_str = data.get("date")
    
    try:
        # Совмещаем дату и время для полной проверки на прошлое
        combined_dt = datetime.strptime(f"{date_str} {time_text}", "%d.%m.%Y %H:%M")
    except ValueError:
        await message.answer("❌ Произошла ошибка при обработке даты и времени. Попробуйте еще раз.")
        return

    # Проверяем, не прошло ли это время
    if combined_dt < datetime.now():
        await message.answer(
            "❌ Выбранное время уже в прошлом. Пожалуйста, введите корректное время:"
        )
        return

    # Проверяем рабочие часы и шаг записи (30 минут)
    hour = combined_dt.hour
    minute = combined_dt.minute
    
    # Время должно быть в диапазоне от WORKING_HOURS_START до WORKING_HOURS_END
    # Если час равен WORKING_HOURS_END, то минута должна быть только 00 (ровно закрытие)
    is_valid_hours = (WORKING_HOURS_START <= hour < WORKING_HOURS_END) or (hour == WORKING_HOURS_END and minute == 0)
    is_valid_step = minute in (0, 30)
    
    if not (is_valid_hours and is_valid_step):
        await message.answer(
            "❌ Нерабочее время или неверный шаг записи.\n"
            f"Запись возможна с {WORKING_HOURS_START}:00 до {WORKING_HOURS_END}:00 каждые 30 минут (например, 10:00, 10:30, 11:00...):"
        )
        return

    # Проверяем занятость времени для выбранной услуги в БД
    service_name = data.get("service_name")
    if database.is_slot_busy(service_name, date_str, time_text):
        await message.answer(
            "❌ К сожалению, данное время для этой услуги уже занято другим клиентом.\n"
            "Пожалуйста, выберите другое время:"
        )
        return

    await state.update_data(time=time_text)
    await state.set_state(BookingStates.waiting_for_name)
    await message.answer(
        f"Время записи: {time_text}\n\n"
        "👤 Пожалуйста, введите ваше имя:"
    )

@router.message(BookingStates.waiting_for_name)
async def process_name(message: Message, state: FSMContext):
    """Обработка ввода имени."""
    name_text = message.text.strip()
    
    if not name_text:
        await message.answer("❌ Имя не может быть пустым. Пожалуйста, введите ваше имя:")
        return

    await state.update_data(name=name_text)
    await state.set_state(BookingStates.waiting_for_phone)
    await message.answer(
        f"Имя: {name_text}\n\n"
        "📞 Пожалуйста, введите ваш номер телефона (только цифры, например, +79991234567 или 89991234567):"
    )

@router.message(BookingStates.waiting_for_phone)
async def process_phone(message: Message, state: FSMContext):
    """Обработка ввода телефона и вывод подтверждения."""
    phone_text = message.text.strip()
    
    # Очищаем телефон от пробелов, скобок и дефисов для гибкости ввода
    cleaned_phone = re.sub(r"[\s\-()]", "", phone_text)
    
    # Проверяем по регулярному выражению
    if not PHONE_REGEX.match(cleaned_phone):
        await message.answer(
            "❌ Неверный формат номера телефона. Номер должен содержать от 10 до 15 цифр.\n"
            "Пожалуйста, введите корректный номер:"
        )
        return

    await state.update_data(phone=cleaned_phone)
    
    # Получаем все собранные данные для отображения подтверждения
    data = await state.get_data()
    
    confirmation_text = (
        "🧐 Пожалуйста, подтвердите правильность введенных данных:\n\n"
        f"🔹 *Услуга:* {data['service_name']}\n"
        f"🔹 *Цена:* {data['price']} $\n"
        f"📅 *Дата:* {data['date']}\n"
        f"🕒 *Время:* {data['time']}\n"
        f"👤 *Имя:* {data['name']}\n"
        f"📞 *Телефон:* {data['phone']}"
    )
    
    await state.set_state(BookingStates.waiting_for_confirmation)
    await message.answer(
        text=confirmation_text,
        reply_markup=get_confirmation_keyboard(),
        parse_mode="Markdown"
    )

@router.callback_query(StateFilter(BookingStates.waiting_for_confirmation), F.data == "confirm_booking")
async def confirm_booking(callback: CallbackQuery, state: FSMContext, bot: Bot):
    """Подтверждение записи: сохранение в БД и запуск планировщика."""
    data = await state.get_data()
    telegram_id = callback.from_user.id
    username = callback.from_user.username or ""
    
    # Повторно проверяем занятость слота перед сохранением (защита от race condition)
    if database.is_slot_busy(data['service_name'], data['date'], data['time']):
        await callback.answer("К сожалению, это время уже успели занять. Выберите другое.", show_alert=True)
        await state.set_state(BookingStates.waiting_for_time)
        await callback.message.answer("Пожалуйста, введите другое время:")
        return

    # Сохраняем в БД
    booking_id = database.add_booking(
        telegram_id=telegram_id,
        username=username,
        name=data['name'],
        phone=data['phone'],
        service=data['service_name'],
        price=data['price'],
        date=data['date'],
        time=data['time']
    )
    
    # Планируем напоминания
    schedule_reminders(
        bot=bot,
        booking_id=booking_id,
        service_name=data['service_name'],
        booking_date=data['date'],
        booking_time=data['time'],
        telegram_id=telegram_id
    )
    
    await state.clear()
    await callback.answer()
    
    success_text = (
        "🎉 *Вы успешно записаны!*\n\n"
        "Мы напомним вам за 1 час и за 1 минуту до записи."
    )
    await callback.message.edit_text(text=success_text, parse_mode="Markdown")

@router.callback_query(StateFilter(BookingStates.waiting_for_confirmation), F.data == "change_booking")
async def change_booking(callback: CallbackQuery, state: FSMContext):
    """Изменение записи - сброс и возврат на ввод даты."""
    await state.set_state(BookingStates.waiting_for_date)
    await callback.answer()
    await callback.message.edit_text(
        "✏️ Хорошо, давайте изменим данные.\n\n"
        "📅 Пожалуйста, введите заново дату записи в формате *ДД.ММ.ГГГГ* (например, 12.07.2026):",
        parse_mode="Markdown"
    )

@router.callback_query(StateFilter(BookingStates.waiting_for_confirmation), F.data == "cancel_booking_process")
async def cancel_booking_process(callback: CallbackQuery, state: FSMContext):
    """Отмена записи во время процесса заполнения."""
    await state.clear()
    await callback.answer()
    await callback.message.edit_text("❌ Процесс записи отменен.")
