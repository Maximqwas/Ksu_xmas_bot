"""Основная логика CTF-квеста: все 7 уровней, 8 вопросов, флаги, артефакты и финал."""

from __future__ import annotations

import asyncio
import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, Message

from config import Config
from db import QuestDatabase
from handlers.common import ensure_state_synced
from handlers.utils import format_countdown, send_video_note_if_set
from keyboards import countdown_refresh_inline, main_reply_keyboard, web_app_inline
from quest_data import build_questions, is_answer_valid, is_flag_valid
from states import QuestStates

logger = logging.getLogger(__name__)
router = Router(name="quest")


# ---------------------------------------------------------------------------
# Блок 0: Старт викторины (Вопросы 1 и 2 -> Ключ доступа к сайту)
# ---------------------------------------------------------------------------
@router.callback_query(F.data == "quest:begin")
async def cb_begin_quest(
    callback: CallbackQuery,
    state: FSMContext,
    db: QuestDatabase,
    config: Config,
) -> None:
    if not callback.from_user or not callback.message:
        return

    await db.upsert_user(callback.from_user.id, QuestStates.waiting_q1.state)
    await state.set_state(QuestStates.waiting_q1)
    questions = build_questions(config)

    await callback.answer("Миссия запущена! 🚀")
    await callback.message.answer(
        f"⚡ <b>Этап 0 · Первичная идентификация агента</b>\n"
        f"Ответь на 2 вопроса, чтобы получить пароль-ключ от веб-терминала Санты.\n\n"
        f"{questions[1].prompt}",
        reply_markup=main_reply_keyboard(),
    )


@router.message(QuestStates.waiting_q1, F.text)
async def handle_q1(
    message: Message, state: FSMContext, db: QuestDatabase, config: Config
) -> None:
    if not message.from_user or not message.text:
        return
    questions = build_questions(config)
    q1 = questions[1]

    if not is_answer_valid(message.text, q1.accepted_answers, q1.allow_substring):
        await message.answer(
            "❌ Неверный ответ. Попробуй ещё раз или нажми <b>«💡 Нужна подсказка»</b>!"
        )
        return

    await db.mark_question_solved(message.from_user.id, 1, QuestStates.waiting_q2.state)
    await state.set_state(QuestStates.waiting_q2)
    await message.answer(f"✅ {q1.success_comment} <b>[Вопросы: 1/8]</b>\n\n{questions[2].prompt}")


@router.message(QuestStates.waiting_q2, F.text)
async def handle_q2(
    message: Message, state: FSMContext, db: QuestDatabase, config: Config
) -> None:
    if not message.from_user or not message.text:
        return
    questions = build_questions(config)
    q2 = questions[2]

    if not is_answer_valid(message.text, q2.accepted_answers, q2.allow_substring):
        await message.answer("❌ Мимо! Подумай ещё или воспользуйся подсказкой 💡")
        return

    await db.mark_question_solved(message.from_user.id, 2, QuestStates.waiting_flag1.state)
    await state.set_state(QuestStates.waiting_flag1)

    kb = web_app_inline(config, label="Открыть Уровень 1 (Сайт)")
    await message.answer(
        f"✅ {q2.success_comment} <b>[Вопросы: 2/8]</b>\n\n"
        f"🔑 <b>Ключ доступа к сайту получен:</b> <code>{config.site_access_key}</code>\n"
        f"<i>(Сохрани первое слово ключа — оно понадобится в финале!)</i>\n\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🌐 <b>УРОВЕНЬ 1 · Разведка / F12 (Сайт)</b>\n"
        f"1. Открой сайт квеста (желательно на ПК, чтобы нажать <b>F12</b>).\n"
        f"2. Введи ключ <code>{config.site_access_key}</code> в новогодний терминал.\n"
        f"3. Исследуй исходный код страницы (HTML-комментарии) — там спрятан зашифрованный флаг в <b>Base64</b>.\n"
        f"4. Декодируй его и пришли мне флаг формата <code>NY2027{{...}}</code>!",
        reply_markup=kb,
    )


# ---------------------------------------------------------------------------
# Уровень 1: Проверка флага F12/Base64 -> Переход к Уровню 2 (Вопрос 3 + Стеганография)
# ---------------------------------------------------------------------------
@router.message(QuestStates.waiting_flag1, F.text)
async def handle_flag1(
    message: Message, state: FSMContext, db: QuestDatabase, config: Config
) -> None:
    if not message.from_user or not message.text:
        return

    if not is_flag_valid(message.text, config.flags.level1):
        await message.answer(
            "❌ Это не тот флаг. Проверь HTML-комментарии через F12 на сайте и декодируй строку Base64 "
            "(формат: <code>NY2027{...}</code>)."
        )
        return

    await db.mark_flag_found(message.from_user.id, "flag_1", QuestStates.waiting_q3.state)
    await state.set_state(QuestStates.waiting_q3)
    questions = build_questions(config)

    await message.answer(
        "🚩 <b>Флаг 1/5 принят!</b> Первый рубеж файрвола пробит! 🔥\n\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "🖼️ <b>УРОВЕНЬ 2 · Стеганография</b>\n"
        "Смотри входящее видеосообщение и готовься к анализу файла..."
    )
    await send_video_note_if_set(message, config.video_notes.level2)
    await message.answer(questions[3].prompt)


# ---------------------------------------------------------------------------
# Уровень 2: Вопрос 3 -> Отправка несжатой картинки -> Проверка Флага 2
# ---------------------------------------------------------------------------
@router.message(QuestStates.waiting_q3, F.text)
async def handle_q3(
    message: Message, state: FSMContext, db: QuestDatabase, config: Config
) -> None:
    if not message.from_user or not message.text:
        return
    questions = build_questions(config)
    q3 = questions[3]

    if not is_answer_valid(message.text, q3.accepted_answers, q3.allow_substring):
        await message.answer("❌ Не тот порт! Попробуй ещё раз или возьми подсказку 💡")
        return

    await db.mark_question_solved(message.from_user.id, 3, QuestStates.waiting_flag2.state)
    await state.set_state(QuestStates.waiting_flag2)

    await message.answer(
        f"✅ {q3.success_comment} <b>[Вопросы: 3/8]</b>\n\n"
        "📎 Отправляю тебе перехваченную новогоднюю открытку <b>файлом без сжатия</b>.\n"
        "Внутри неё (в метаданных и в конце бинарного файла) спрятан второй флаг. "
        "Извлеки его и отправь мне в формате <code>NY2027{...}</code>!"
    )

    if config.stego_image_path.exists():
        await message.answer_document(
            document=FSInputFile(config.stego_image_path),
            caption="🖼️ Артефакт Уровня 2 (отправлен без сжатия — метаданные и хвост файла сохранены).",
        )
    else:
        logger.error("Файл стеганографии не найден: %s", config.stego_image_path)
        await message.answer(
            "⚠️ <i>[Для админа]</i> Файл картинки не найден по пути "
            f"<code>{config.stego_image_path}</code>. Запусти <code>python bot/scripts/embed_stego.py</code>!"
        )


@router.message(QuestStates.waiting_flag2, F.text)
async def handle_flag2(
    message: Message, state: FSMContext, db: QuestDatabase, config: Config
) -> None:
    if not message.from_user or not message.text:
        return

    if not is_flag_valid(message.text, config.flags.level2):
        await message.answer(
            "❌ Неверный флаг. Скачай присланный PNG как файл и загляни в метаданные или в самый конец файла "
            "(<code>strings</code> / <code>exiftool</code> / Блокнот)."
        )
        return

    await db.mark_flag_found(message.from_user.id, "flag_2", QuestStates.waiting_q4.state)
    await state.set_state(QuestStates.waiting_q4)
    questions = build_questions(config)

    await message.answer(
        "🚩 <b>Флаг 2/5 принят!</b> Отличная работа со стеганографией! 🕵️‍♀️\n\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "🔐 <b>УРОВЕНЬ 3 · Криптография и перехват</b>"
    )
    await send_video_note_if_set(message, config.video_notes.level3)
    await message.answer(questions[4].prompt)


# ---------------------------------------------------------------------------
# Уровень 3: Вопрос 4 -> Перехваченная переписка (Морзе из эмодзи + Цезарь) -> Флаг 3
# ---------------------------------------------------------------------------
@router.message(QuestStates.waiting_q4, F.text)
async def handle_q4(
    message: Message, state: FSMContext, db: QuestDatabase, config: Config
) -> None:
    if not message.from_user or not message.text:
        return
    questions = build_questions(config)
    q4 = questions[4]

    if not is_answer_valid(message.text, q4.accepted_answers, q4.allow_substring):
        await message.answer("❌ Не совсем! Попробуй ещё раз или нажми «💡 Нужна подсказка».")
        return

    await db.mark_question_solved(message.from_user.id, 4, QuestStates.waiting_flag3.state)
    await state.set_state(QuestStates.waiting_flag3)

    intercepted_msg = (
        f"✅ {q4.success_comment} <b>[Вопросы: 4/8]</b>\n\n"
        "📡 <b>ПЕРЕХВАЧЕННАЯ ПЕРЕПИСКА (канал #dark-olivie):</b>\n"
        "<blockquote>"
        "<b>Grinch_0x26:</b> Ёлочная гирлянда мигает первую часть пароля (💡 = точка, ⚫ = тире):\n"
        "<code>💡💡⚫💡 / 💡⚫💡 / ⚫⚫⚫ / 💡💡💡 / ⚫</code>\n\n"
        "<b>Krampus.exe:</b> Принял! А вторую часть я сдвинул шифром Цезаря (<b>ROT+3</b>, латиница):\n"
        "<code>FUBSW2</code>\n\n"
        "<b>Grinch_0x26:</b> Склеим их через нижнее подчёркивание внутри <code>NY2027{...}</code> — никто не взломает! 😈"
        "</blockquote>\n\n"
        "Расшифруй обе части и отправь мне флаг формата <code>NY2027{ЧАСТЬ1_ЧАСТЬ2}</code>!"
    )
    await message.answer(intercepted_msg)


@router.message(QuestStates.waiting_flag3, F.text)
async def handle_flag3(
    message: Message, state: FSMContext, db: QuestDatabase, config: Config
) -> None:
    if not message.from_user or not message.text:
        return

    if not is_flag_valid(message.text, config.flags.level3):
        await message.answer(
            "❌ Неверный флаг. Проверь расшифровку Морзе (5 букв) и обратный сдвиг Цезаря (-3) для <code>FUBSW2</code>."
        )
        return

    await db.mark_flag_found(message.from_user.id, "flag_3", QuestStates.waiting_q5.state)
    await state.set_state(QuestStates.waiting_q5)
    questions = build_questions(config)

    await message.answer(
        "🚩 <b>Флаг 3/5 принят!</b> Криптоанализ пройден блестяще! ⚡\n\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "💉 <b>УРОВЕНЬ 4 · Имитация SQL-инъекции (Сайт)</b>"
    )
    await send_video_note_if_set(message, config.video_notes.level4)
    await message.answer(questions[5].prompt)


# ---------------------------------------------------------------------------
# Уровень 4: Вопрос 5 -> SQLi на сайте -> Флаг 4
# ---------------------------------------------------------------------------
@router.message(QuestStates.waiting_q5, F.text)
async def handle_q5(
    message: Message, state: FSMContext, db: QuestDatabase, config: Config
) -> None:
    if not message.from_user or not message.text:
        return
    questions = build_questions(config)
    q5 = questions[5]

    if not is_answer_valid(message.text, q5.accepted_answers, q5.allow_substring):
        await message.answer("❌ Не угадала! Попробуй ещё раз или возьми подсказку 💡")
        return

    await db.mark_question_solved(message.from_user.id, 5, QuestStates.waiting_flag4.state)
    await state.set_state(QuestStates.waiting_flag4)

    kb = web_app_inline(config, section="#admin-panel", label="Панель администратора Санты")
    await message.answer(
        f"✅ {q5.success_comment} <b>[Вопросы: 5/8]</b>\n\n"
        "🌐 Открой на сайте вкладку <b>«Панель администратора Санты»</b>.\n"
        "Проведи учебную SQL-инъекцию в форме входа, чтобы обойти проверку пароля, "
        "забери 4-й флаг и отправь его сюда!",
        reply_markup=kb,
    )


@router.message(QuestStates.waiting_flag4, F.text)
async def handle_flag4(
    message: Message, state: FSMContext, db: QuestDatabase, config: Config
) -> None:
    if not message.from_user or not message.text:
        return

    if not is_flag_valid(message.text, config.flags.level4):
        await message.answer(
            "❌ Неверный флаг. Зайди в «Панель администратора Санты» на сайте и используй SQL-инъекцию "
            "(например, <code>' OR 1=1 --</code>)."
        )
        return

    await db.mark_flag_found(message.from_user.id, "flag_4", QuestStates.waiting_q6.state)
    await state.set_state(QuestStates.waiting_q6)
    questions = build_questions(config)

    await message.answer(
        "🚩 <b>Флаг 4/5 принят!</b> Админка Санты взломана чисто и элегантно! 💉✨\n\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "🍪 <b>УРОВЕНЬ 5 · Контроль доступа и разведка (Сайт)</b>"
    )
    await send_video_note_if_set(message, config.video_notes.level5)
    await message.answer(questions[6].prompt)


# ---------------------------------------------------------------------------
# Уровень 5: Вопрос 6 -> Кабинет Санты (Cookie / LocalStorage) -> Флаг 5
# ---------------------------------------------------------------------------
@router.message(QuestStates.waiting_q6, F.text)
async def handle_q6(
    message: Message, state: FSMContext, db: QuestDatabase, config: Config
) -> None:
    if not message.from_user or not message.text:
        return
    questions = build_questions(config)
    q6 = questions[6]

    if not is_answer_valid(message.text, q6.accepted_answers, q6.allow_substring):
        await message.answer("❌ Не тот файл! Подумай про поисковых роботов или возьми подсказку 💡")
        return

    await db.mark_question_solved(message.from_user.id, 6, QuestStates.waiting_flag5.state)
    await state.set_state(QuestStates.waiting_flag5)

    kb = web_app_inline(config, section="#santa-cabinet", label="Кабинет Санты")
    await message.answer(
        f"✅ {q6.success_comment} <b>[Вопросы: 6/8]</b>\n\n"
        "🌐 Перейди на сайте в раздел <b>«Кабинет Санты»</b>.\n"
        "Сейчас система выдаёт отказ доступа (<code>is_admin = false</code> / <code>role = guest</code>).\n"
        "Повысь себе привилегии через DevTools (F12 → LocalStorage или Cookies), "
        "забери 5-й флаг и отправь его мне!",
        reply_markup=kb,
    )


@router.message(QuestStates.waiting_flag5, F.text)
async def handle_flag5(
    message: Message, state: FSMContext, db: QuestDatabase, config: Config
) -> None:
    if not message.from_user or not message.text:
        return

    if not is_flag_valid(message.text, config.flags.level5):
        await message.answer(
            "❌ Неверный флаг. Измени <code>is_admin</code> на <code>true</code> в LocalStorage "
            "(или cookie <code>role=admin</code>) в разделе «Кабинет Санты» и нажми «Проверить доступ»."
        )
        return

    await db.mark_flag_found(message.from_user.id, "flag_5", QuestStates.waiting_q7_trigger.state)
    await state.set_state(QuestStates.waiting_q7_trigger)

    kb = web_app_inline(config, section="robots.txt", label="Проверить robots.txt")
    await message.answer(
        "🚩 <b>Флаг 5/5 принят!</b> Все 5 флагов собраны! 🎉\n\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "🕵️‍♀️ <b>УРОВЕНЬ 6 · Скрытый чекпоинт / OSINT</b>\n"
        "Внимание! Система обнаружила замаскированный <b>7-й скрытый протокол</b>.\n"
        "Чтобы его активировать:\n"
        "1. Загляни в <code>/robots.txt</code> на сайте квеста.\n"
        "2. Найди там скрытый путь и перейди по нему.\n"
        "3. Найди замаскированный <b>секретный триггер-код</b> и отправь его мне сюда!",
        reply_markup=kb,
    )
    await send_video_note_if_set(message, config.video_notes.level6)


# ---------------------------------------------------------------------------
# Уровень 6: Скрытый триггер -> Скрытый вопрос 7 -> Финальный вопрос 8
# ---------------------------------------------------------------------------
@router.message(QuestStates.waiting_q7_trigger, Command("heartbeat_2027"))
@router.message(QuestStates.waiting_q7_trigger, F.text)
async def handle_q7_trigger(
    message: Message, state: FSMContext, db: QuestDatabase, config: Config
) -> None:
    if not message.from_user or not message.text:
        return

    cleaned = message.text.strip().lstrip("/").upper()
    if cleaned != config.hidden_q7_trigger.upper():
        await message.answer(
            "🔍 Триггер не распознан. Проверь <code>/robots.txt</code> → скрытую страницу "
            "и найди код активации (начинается на <code>HEARTBEAT_...</code>)."
        )
        return

    await db.set_state(message.from_user.id, QuestStates.waiting_q7.state)
    await state.set_state(QuestStates.waiting_q7)
    questions = build_questions(config)

    await message.answer(
        "🔓 <b>Скрытый чекпоинт активирован!</b>\n\n" + questions[7].prompt
    )


@router.message(QuestStates.waiting_q7, F.text)
async def handle_q7(
    message: Message, state: FSMContext, db: QuestDatabase, config: Config
) -> None:
    if not message.from_user or not message.text:
        return
    questions = build_questions(config)
    q7 = questions[7]

    if not is_answer_valid(message.text, q7.accepted_answers, q7.allow_substring):
        await message.answer(
            "❤️ Почти! Проверь нашу дату (или подсказку на секретной странице) и напиши ещё раз 😉"
        )
        return

    await db.mark_question_solved(message.from_user.id, 7, QuestStates.waiting_q8.state)
    await state.set_state(QuestStates.waiting_q8)
    await message.answer(
        f"💖 {q7.success_comment} <b>[Вопросы: 7/8]</b>\n\n{questions[8].prompt}"
    )


@router.message(QuestStates.waiting_q8, F.text)
async def handle_q8(
    message: Message, state: FSMContext, db: QuestDatabase, config: Config
) -> None:
    if not message.from_user or not message.text:
        return
    questions = build_questions(config)
    q8 = questions[8]

    if not is_answer_valid(message.text, q8.accepted_answers, q8.allow_substring):
        await message.answer("❌ Попробуй ещё раз! Вспомни три главных принципа ИБ (CIA) 💡")
        return

    await db.mark_question_solved(message.from_user.id, 8, QuestStates.waiting_final_code.state)
    await state.set_state(QuestStates.waiting_final_code)

    await message.answer(
        f"✅ {q8.success_comment} <b>[Вопросы: 8/8]</b> 🎓🔥\n\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "👑 <b>УРОВЕНЬ 7 · ФИНАЛЬНЫЙ БОСС</b>\n"
        "Баг 2026 года повержен, но главный подарок закрыт в зашифрованном ZIP-архиве!\n\n"
        "🔑 <b>Формула пароля от архива:</b>\n"
        "<code>[Первое слово ключа сайта]-[Порт SSH из вопроса 3]-[Число лет из вопроса 7]</code>\n"
        "<i>(Все буквы заглавные, через дефис, без пробелов)</i>\n\n"
        "Распакуй архив, открой свой сертификат внутри и пришли мне <b>Финальный Мастер-Код</b>!"
    )
    await send_video_note_if_set(message, config.video_notes.final_boss)

    if config.final_zip_path.exists():
        await message.answer_document(
            document=FSInputFile(config.final_zip_path),
            caption="📦 Финальный зашифрованный архив 2027 года. Внутри — сертификат и главный код!",
        )
    else:
        logger.error("Финальный ZIP-архив не найден: %s", config.final_zip_path)
        await message.answer(
            "⚠️ <i>[Для админа]</i> Архив не найден по пути "
            f"<code>{config.final_zip_path}</code>. Запусти <code>python bot/scripts/create_final_zip.py</code>!"
        )


# ---------------------------------------------------------------------------
# Уровень 7: Финальный мастер-код -> Обратный отсчёт и финальный кружочек
# ---------------------------------------------------------------------------
async def _live_countdown_ticks(msg: Message, config: Config, ticks: int = 6, interval: int = 10) -> None:
    """Обновляет сообщение с таймером несколько раз в реальном времени."""
    for _ in range(ticks):
        await asyncio.sleep(interval)
        try:
            await msg.edit_text(format_countdown(config), reply_markup=countdown_refresh_inline())
        except Exception:
            break


@router.message(QuestStates.waiting_final_code, F.text)
async def handle_final_code(
    message: Message, state: FSMContext, db: QuestDatabase, config: Config
) -> None:
    if not message.from_user or not message.text:
        return

    if not is_flag_valid(message.text, config.final_master_code):
        await message.answer(
            "❌ Неверный мастер-код. Распакуй ZIP-архив и скопируй код из сертификата "
            "(начинается на <code>MASTER-NY2027-...</code>)."
        )
        return

    progress = await db.mark_completed(message.from_user.id, QuestStates.completed.state)
    await state.set_state(QuestStates.completed)

    await message.answer(
        f"🎆🏆 <b>ROOT ACCESS 2027 ПОЛУЧЕН!</b> 🏆🎆\n\n"
        f"Агент <b>{config.agent_name}</b>, ты блестяще прошла операцию "
        f"<b>«Santa's Firewall»</b>!\n\n"
        f"📊 <b>Итоги миссии:</b>\n"
        f"• Вопросы: <b>{len(progress.questions_solved)}/8</b> ✅\n"
        f"• Флаги NY2027: <b>5/5</b> 🚩\n"
        f"• Использовано подсказок: <b>{progress.hints_used}</b> 💡\n\n"
        f"Я очень горжусь тобой и твоим выпуском по кибербезопасности! "
        f"Подарки и Оливье спасены, а главный сюрприз ждёт тебя под ёлкой ❤️🎄✨"
    )

    await send_video_note_if_set(message, config.video_notes.finale)

    timer_msg = await message.answer(
        format_countdown(config),
        reply_markup=countdown_refresh_inline(),
    )
    asyncio.create_task(_live_countdown_ticks(timer_msg, config))


@router.message(QuestStates.completed, F.text)
async def handle_completed(message: Message, config: Config) -> None:
    await message.answer(
        f"🎄 Миссия уже пройдена на 100%, Агент {config.agent_name}! "
        "Можешь проверить таймер командой /timer или посмотреть статистику в «📊 Прогресс» ✨"
    )


# ---------------------------------------------------------------------------
# Fallback: если бот перезагрузился и FSM пуст — восстанавливаем из SQLite
# ---------------------------------------------------------------------------
@router.message(F.text)
async def handle_unmatched_text(
    message: Message, state: FSMContext, db: QuestDatabase, config: Config
) -> None:
    if not message.from_user:
        return
    restored = await ensure_state_synced(message.from_user.id, state, db)
    if restored:
        await message.answer(
            "🔄 Твоя сессия была восстановлена после перезапуска сервера! "
            "Отправь свой ответ ещё раз, пожалуйста ✨"
        )
    else:
        await message.answer(
            "👋 Привет! Нажми /start, чтобы начать новогодний CTF-квест!"
        )
