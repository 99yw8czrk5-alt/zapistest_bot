from aiogram.fsm.state import StatesGroup, State

class BookingStates(StatesGroup):
    waiting_for_date = State()          # Ожидание ввода даты (ДД.ММ.ГГГГ)
    waiting_for_time = State()          # Ожидание ввода времени (ЧЧ:ММ)
    waiting_for_name = State()          # Ожидание ввода имени клиента
    waiting_for_phone = State()         # Ожидание ввода номера телефона
    waiting_for_confirmation = State()  # Ожидание подтверждения записи (кнопки)

class CancelStates(StatesGroup):
    waiting_for_cancel_confirm = State() # Ожидание подтверждения отмены записи
