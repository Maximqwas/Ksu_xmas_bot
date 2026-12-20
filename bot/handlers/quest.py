"""Основная логика CTF-квеста: все 7 уровней, 8 вопросов, флаги, артефакты и финал.

Все тексты сообщений, вопросы и подсказки вынесены в bot/content.py.
"""

from __future__ import annotations

import asyncio
import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, Message

from config import Config
from content import BUTTONS, MESSAGES
from db import QuestDatabase
from handlers.common import ensure_state_synced
from handlers.utils import format_countdown, send_question, send_video_note_if_set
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

    await callback.answer(MESSAGES["quest_begin_toast"])
    await send_question(
        callback.message,
        questions[1],
        text=MESSAGES["stage0_intro"].format(q1_prompt=questions[1].prompt),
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
        await message.answer(MESSAGES["q1_wrong"])
        return

    await db.mark_question_solved(message.from_user.id, 1, QuestStates.waiting_q2.state)
    await state.set_state(QuestStates.waiting_q2)
    await send_question(
        message,
        questions[2],
        text=f"✅ {q1.success_comment} <b>[Вопросы: 1/8]</b>\n\n{questions[2].prompt}",
    )


@router.message(QuestStates.waiting_q2, F.text)
async def handle_q2(
    message: Message, state: FSMContext, db: QuestDatabase, config: Config
) -> None:
    if not message.from_user or not message.text:
        return
    questions = build_questions(config)
    q2 = questions[2]

    if not is_answer_valid(message.text, q2.accepted_answers, q2.allow_substring):
        await message.answer(MESSAGES["q2_wrong"])
        return

    await db.mark_question_solved(message.from_user.id, 2, QuestStates.waiting_flag1.state)
    await state.set_state(QuestStates.waiting_flag1)

    kb = web_app_inline(config, label=BUTTONS["open_level1"])
    await message.answer(
        MESSAGES["level1_intro"].format(
            success_comment=q2.success_comment,
            site_access_key=config.site_access_key,
        ),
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
        await message.answer(MESSAGES["flag1_wrong"])
        return

    await db.mark_flag_found(message.from_user.id, "flag_1", QuestStates.waiting_q3.state)
    await state.set_state(QuestStates.waiting_q3)
    questions = build_questions(config)

    await message.answer(MESSAGES["flag1_ok"])
    await send_video_note_if_set(message, config.video_notes.level2)
    await send_question(message, questions[3])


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
        await message.answer(MESSAGES["q3_wrong"])
        return

    await db.mark_question_solved(message.from_user.id, 3, QuestStates.waiting_flag2.state)
    await state.set_state(QuestStates.waiting_flag2)

    await message.answer(MESSAGES["level2_file_intro"].format(success_comment=q3.success_comment))

    if config.stego_image_path.exists():
        await message.answer_document(
            document=FSInputFile(config.stego_image_path),
            caption=MESSAGES["level2_file_caption"],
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
        await message.answer(MESSAGES["flag2_wrong"])
        return

    await db.mark_flag_found(message.from_user.id, "flag_2", QuestStates.waiting_q4.state)
    await state.set_state(QuestStates.waiting_q4)
    questions = build_questions(config)

    await message.answer(MESSAGES["flag2_ok"])
    await send_video_note_if_set(message, config.video_notes.level3)
    await send_question(message, questions[4])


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
        await message.answer(MESSAGES["q4_wrong"])
        return

    await db.mark_question_solved(message.from_user.id, 4, QuestStates.waiting_flag3.state)
    await state.set_state(QuestStates.waiting_flag3)

    await message.answer(MESSAGES["level3_intercepted"].format(success_comment=q4.success_comment))


@router.message(QuestStates.waiting_flag3, F.text)
async def handle_flag3(
    message: Message, state: FSMContext, db: QuestDatabase, config: Config
) -> None:
    if not message.from_user or not message.text:
        return

    if not is_flag_valid(message.text, config.flags.level3):
        await message.answer(MESSAGES["flag3_wrong"])
        return

    await db.mark_flag_found(message.from_user.id, "flag_3", QuestStates.waiting_q5.state)
    await state.set_state(QuestStates.waiting_q5)
    questions = build_questions(config)

    await message.answer(MESSAGES["flag3_ok"])
    await send_video_note_if_set(message, config.video_notes.level4)
    await send_question(message, questions[5])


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
        await message.answer(MESSAGES["q5_wrong"])
        return

    await db.mark_question_solved(message.from_user.id, 5, QuestStates.waiting_flag4.state)
    await state.set_state(QuestStates.waiting_flag4)

    kb = web_app_inline(config, section="#admin-panel", label=BUTTONS["open_level4"])
    await message.answer(
        MESSAGES["level4_intro"].format(success_comment=q5.success_comment),
        reply_markup=kb,
    )


@router.message(QuestStates.waiting_flag4, F.text)
async def handle_flag4(
    message: Message, state: FSMContext, db: QuestDatabase, config: Config
) -> None:
    if not message.from_user or not message.text:
        return

    if not is_flag_valid(message.text, config.flags.level4):
        await message.answer(MESSAGES["flag4_wrong"])
        return

    await db.mark_flag_found(message.from_user.id, "flag_4", QuestStates.waiting_q6.state)
    await state.set_state(QuestStates.waiting_q6)
    questions = build_questions(config)

    await message.answer(MESSAGES["flag4_ok"])
    await send_video_note_if_set(message, config.video_notes.level5)
    await send_question(message, questions[6])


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
        await message.answer(MESSAGES["q6_wrong"])
        return

    await db.mark_question_solved(message.from_user.id, 6, QuestStates.waiting_flag5.state)
    await state.set_state(QuestStates.waiting_flag5)

    kb = web_app_inline(config, section="#santa-cabinet", label=BUTTONS["open_level5"])
    await message.answer(
        MESSAGES["level5_intro"].format(success_comment=q6.success_comment),
        reply_markup=kb,
    )


@router.message(QuestStates.waiting_flag5, F.text)
async def handle_flag5(
    message: Message, state: FSMContext, db: QuestDatabase, config: Config
) -> None:
    if not message.from_user or not message.text:
        return

    if not is_flag_valid(message.text, config.flags.level5):
        await message.answer(MESSAGES["flag5_wrong"])
        return

    await db.mark_flag_found(message.from_user.id, "flag_5", QuestStates.waiting_q7_trigger.state)
    await state.set_state(QuestStates.waiting_q7_trigger)

    kb = web_app_inline(config, section="robots.txt", label=BUTTONS["open_robots"])
    await message.answer(MESSAGES["flag5_ok"], reply_markup=kb)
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
        await message.answer(MESSAGES["q7_trigger_wrong"])
        return

    await db.set_state(message.from_user.id, QuestStates.waiting_q7.state)
    await state.set_state(QuestStates.waiting_q7)
    questions = build_questions(config)

    await send_question(
        message,
        questions[7],
        text=MESSAGES["q7_unlocked"].format(q7_prompt=questions[7].prompt),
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
        await message.answer(MESSAGES["q7_wrong"])
        return

    await db.mark_question_solved(message.from_user.id, 7, QuestStates.waiting_q8.state)
    await state.set_state(QuestStates.waiting_q8)
    await send_question(
        message,
        questions[8],
        text=f"💖 {q7.success_comment} <b>[Вопросы: 7/8]</b>\n\n{questions[8].prompt}",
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
        await message.answer(MESSAGES["q8_wrong"])
        return

    await db.mark_question_solved(message.from_user.id, 8, QuestStates.waiting_final_code.state)
    await state.set_state(QuestStates.waiting_final_code)

    await message.answer(
        MESSAGES["level7_boss_intro"].format(success_comment=q8.success_comment)
    )
    await send_video_note_if_set(message, config.video_notes.final_boss)

    if config.final_zip_path.exists():
        await message.answer_document(
            document=FSInputFile(config.final_zip_path),
            caption=MESSAGES["level7_zip_caption"],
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
        await message.answer(MESSAGES["final_code_wrong"])
        return

    progress = await db.mark_completed(message.from_user.id, QuestStates.completed.state)
    await state.set_state(QuestStates.completed)

    await message.answer(
        MESSAGES["finale_congrats"].format(
            agent_name=config.agent_name,
            q_count=len(progress.questions_solved),
            hints_used=progress.hints_used,
        )
    )

    await send_video_note_if_set(message, config.video_notes.finale)

    timer_msg = await message.answer(
        format_countdown(config),
        reply_markup=countdown_refresh_inline(),
    )
    asyncio.create_task(_live_countdown_ticks(timer_msg, config))


@router.message(QuestStates.completed, F.text)
async def handle_completed(message: Message, config: Config) -> None:
    await message.answer(MESSAGES["already_completed"].format(agent_name=config.agent_name))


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
        await message.answer(MESSAGES["unmatched_restored"])
    else:
        await message.answer(MESSAGES["unmatched_new"])
