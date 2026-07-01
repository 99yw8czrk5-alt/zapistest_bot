from datetime import datetime
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from config import ADMIN_IDS
from keyboards import get_admin_keyboard
import database

router = Router()

def is_admin(user_id: int) -> bool:
    """Проверяет, является ли пользователь администратором."""
    return user_id in ADMIN_IDS

def format_booking_row(booking) -> str:
    """Форматирует одну запись для админ-панели."""
    username_val = f"@{booking['username']}" if booking['username'] else "нет"
    return (
        f"👤 *Клиент:* {booking['name']} ({username_val})\n"
        f"📞 *Тел:* {booking['phone']}\n"
        f"✂️ *Услуга:* {booking['service']} — {booking['price']} $\n"
        f"📅 *Время:* {booking['date']} в {booking['time']}\n"
        f"⚙️ *Статус:* {booking['status']}\n"
        f"━"
    )

@router.message(Command("admin"))
async def cmd_admin(message: Message):
    """Обработчик команды /admin."""
    if not is_admin(message.from_user.id):
        await message.answer("❌ У вас нет прав доступа к этой команде.")
        return
        
    await message.answer(
        "🛠️ Панель администратора. Выберите раздел:",
        reply_markup=get_admin_keyboard()
    )

@router.callback_query(F.data == "admin_all_active")
async def admin_all_active(callback: CallbackQuery):
    """Отображение всех активных записей."""
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещен", show_alert=True)
        return
        
    bookings = database.get_all_active_bookings()
    await callback.answer()
    
    if not bookings:
        await callback.message.answer("📭 Активных записей нет.")
        return
        
    response = ["📋 *Все активные записи:*\n━"]
    for b in bookings:
        response.append(format_booking_row(b))
        
    # Разбиваем сообщение, если оно слишком длинное (лимит Telegram 4096 символов)
    text_content = "\n".join(response)
    if len(text_content) > 4000:
        # Для простоты разобьем по частям
        parts = [text_content[i:i+4000] for i in range(0, len(text_content), 4000)]
        for part in parts:
            await callback.message.answer(part, parse_mode="Markdown")
    else:
        await callback.message.answer(text_content, parse_mode="Markdown")

@router.callback_query(F.data == "admin_today")
async def admin_today(callback: CallbackQuery):
    """Отображение записей на сегодня."""
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещен", show_alert=True)
        return
        
    today_str = datetime.now().strftime("%d.%m.%Y")
    bookings = database.get_bookings_for_today(today_str)
    await callback.answer()
    
    if not bookings:
        await callback.message.answer(f"📭 На сегодня ({today_str}) записей нет.")
        return
        
    response = [f"📅 *Записи на сегодня ({today_str}):*\n━"]
    for b in bookings:
        response.append(format_booking_row(b))
        
    text_content = "\n".join(response)
    if len(text_content) > 4000:
        parts = [text_content[i:i+4000] for i in range(0, len(text_content), 4000)]
        for part in parts:
            await callback.message.answer(part, parse_mode="Markdown")
    else:
        await callback.message.answer(text_content, parse_mode="Markdown")

@router.callback_query(F.data == "admin_cancelled")
async def admin_cancelled(callback: CallbackQuery):
    """Отображение отмененных записей."""
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещен", show_alert=True)
        return
        
    bookings = database.get_cancelled_bookings()
    await callback.answer()
    
    if not bookings:
        await callback.message.answer("📭 Отмененных записей нет.")
        return
        
    response = ["🗑️ *Отменённые записи:*\n━"]
    for b in bookings:
        response.append(format_booking_row(b))
        
    text_content = "\n".join(response)
    if len(text_content) > 4000:
        parts = [text_content[i:i+4000] for i in range(0, len(text_content), 4000)]
        for part in parts:
            await callback.message.answer(part, parse_mode="Markdown")
    else:
        await callback.message.answer(text_content, parse_mode="Markdown")
