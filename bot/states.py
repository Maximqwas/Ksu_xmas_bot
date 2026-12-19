"""FSM-состояния новогоднего CTF-квеста."""

from aiogram.fsm.state import State, StatesGroup


class QuestStates(StatesGroup):
    # Блок 0: Старт и викторина для получения ключа от сайта
    waiting_q1 = State()
    waiting_q2 = State()

    # Уровень 1: Разведка / F12 + Base64 на сайте
    waiting_flag1 = State()

    # Уровень 2: Стеганография (картинка без сжатия) + вопрос 3
    waiting_q3 = State()
    waiting_flag2 = State()

    # Уровень 3: Криптография (Морзе из эмодзи + шифр Цезаря) + вопрос 4
    waiting_q4 = State()
    waiting_flag3 = State()

    # Уровень 4: Имитация SQL-инъекции на сайте + вопрос 5
    waiting_q5 = State()
    waiting_flag4 = State()

    # Уровень 5: Доступ (cookie/localStorage) + robots.txt + /secret-gift-2027 + вопрос 6
    waiting_q6 = State()
    waiting_flag5 = State()

    # Уровень 6: Скрытый чекпоинт (триггер -> скрытый вопрос 7 -> финальный вопрос 8)
    waiting_q7_trigger = State()
    waiting_q7 = State()
    waiting_q8 = State()

    # Уровень 7: Финальный босс (запароленный ZIP-архив -> мастер-код -> таймер и финал)
    waiting_final_code = State()
    completed = State()


class AdminStates(StatesGroup):
    waiting_media_for_id = State()
