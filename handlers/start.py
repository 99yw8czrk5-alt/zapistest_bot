from aiogram import Router, F, Bot
from aiogram.filters import CommandStart, StateFilter
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

import database
from keyboards import get_main_menu_keyboard, get_cancel_confirmation_keyboard
from states import CancelStates

router = Router()

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    """Обработчик команды /start."""
    await state.clear() # Сбрасываем FSM состояние, если было
    
    welcome_text = (
        "👋 Здравствуйте! Добро пожаловать в сервис онлайн-записи.\n\n"
        "Выберите интересующую вас услугу из меню ниже или воспользуйтесь кнопками управления вашей записью."
    )
    await message.answer(
        text=welcome_text,
        reply_markup=get_main_menu_keyboard()
    )

@router.message(F.text == "Моя запись")
async def view_booking(message: Message):
    """Обработчик кнопки 'Моя запись'."""
    booking = database.get_active_booking(message.from_user.id)
    
    if not booking:
        await message.answer("У вас пока нет активной записи.")
        return
        
    booking_details = (
        "📋 Ваша активная запись:\n\n"
        f"🔹 Услуга: {booking['service']}\n"
        f"🔹 Цена: {booking['price']} $\n"
        f"📅 Дата: {booking['date']}\n"
        f"🕒 Время: {booking['time']}\n"
        f"👤 Имя: {booking['name']}\n"
        f"📞 Телефон: {booking['phone']}"
    )
    await message.answer(booking_details)

@router.message(F.text == "Отменить запись")
async def start_cancel_booking(message: Message, state: FSMContext):
    """Начало процесса отмены записи."""
    booking = database.get_active_booking(message.from_user.id)
    
    if not booking:
        await message.answer("У вас пока нет активной записи.")
        return
        
    booking_details = (
        "Вы хотите отменить следующую запись?\n\n"
        f"🔹 Услуга: {booking['service']}\n"
        f"📅 Дата: {booking['date']}\n"
        f"🕒 Время: {booking['time']}\n\n"
        "Подтвердите отмену записи:"
    )
    
    await state.set_state(CancelStates.waiting_for_cancel_confirm)
    await message.answer(
        text=booking_details,
        reply_markup=get_cancel_confirmation_keyboard()
    )

@router.callback_query(StateFilter(CancelStates.waiting_for_cancel_confirm), F.data == "cancel_yes")
async def cancel_booking_confirm(callback: CallbackQuery, state: FSMContext):
    """Подтверждение отмены записи."""
    telegram_id = callback.from_user.id
    success = database.cancel_active_booking(telegram_id)
    
    await state.clear()
    await callback.answer() # Убираем часы с кнопки
    
    if success:
        await callback.message.edit_text("🔥 Запись успешно отменена.")
    else:
        await callback.message.edit_text("Не удалось отменить запись. Возможно, у вас нет активных записей.")

@router.callback_query(StateFilter(CancelStates.waiting_for_cancel_confirm), F.data == "cancel_no")
async def cancel_booking_decline(callback: CallbackQuery, state: FSMContext):
    """Отказ от отмены записи."""
    await state.clear()
    await callback.answer()
    await callback.message.edit_text("🔙 Отмена записи отменена. Ваша запись остаётся в силе.")

@router.message(StateFilter(None))
async def catch_all_start(message: Message, state: FSMContext):
    """Обработка любых неопознанных сообщений — перенаправление на команду /start."""
    await cmd_start(message, state)
