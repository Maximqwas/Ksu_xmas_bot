"""Общие команды: /start, /status, /hint, /site, /timer и восстановление сессии."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from config import Config
from content import MESSAGES, STAGE_LABELS
from db import QuestDatabase
from handlers.utils import (
    format_countdown,
    format_status_text,
    send_video_note_if_set,
)
from keyboards import (
    BTN_HINT,
    BTN_SITE,
    BTN_STATUS,
    countdown_refresh_inline,
    main_reply_keyboard,
    start_quest_inline,
    web_app_inline,
)
from quest_data import STATE_HINTS, build_questions
from states import QuestStates

router = Router(name="common")

STATE_TO_QUESTION: dict[str, int] = {
    QuestStates.waiting_q1.state: 1,
    QuestStates.waiting_q2.state: 2,
    QuestStates.waiting_q3.state: 3,
    QuestStates.waiting_q4.state: 4,
    QuestStates.waiting_q5.state: 5,
    QuestStates.waiting_q6.state: 6,
    QuestStates.waiting_q7.state: 7,
    QuestStates.waiting_q8.state: 8,
}


async def ensure_state_synced(user_id: int, state: FSMContext, db: QuestDatabase) -> str | None:
    """Если бот перезапустился (MemoryStorage пуст), восстанавливает состояние из SQLite."""
    current = await state.get_state()
    if current:
        return current
    progress = await db.get_progress(user_id)
    if progress and progress.current_state:
        await state.set_state(progress.current_state)
        return progress.current_state
    return None


@router.message(CommandStart())
async def cmd_start(
    message: Message,
    state: FSMContext,
    db: QuestDatabase,
    config: Config,
) -> None:
    if not message.from_user:
        return

    progress = await db.get_progress(message.from_user.id)
    if progress and progress.current_state != QuestStates.completed.state:
        await state.set_state(progress.current_state)
        stage_name = STAGE_LABELS.get(progress.current_state, progress.current_state)
        await message.answer(
            MESSAGES["session_restored"].format(
                agent_name=config.agent_name,
                stage_name=stage_name,
            ),
            reply_markup=main_reply_keyboard(),
        )
        return

    welcome_text = MESSAGES["welcome"].format(agent_name=config.agent_name)
    await message.answer(welcome_text, reply_markup=main_reply_keyboard())
    await send_video_note_if_set(message, config.video_notes.intro)
    await message.answer(MESSAGES["welcome_cta"], reply_markup=start_quest_inline())


@router.message(Command("status"))
@router.message(F.text == BTN_STATUS)
async def cmd_status(
    message: Message,
    state: FSMContext,
    db: QuestDatabase,
    config: Config,
) -> None:
    if not message.from_user:
        return
    await ensure_state_synced(message.from_user.id, state, db)
    progress = await db.get_progress(message.from_user.id)
    await message.answer(format_status_text(progress, config), reply_markup=main_reply_keyboard())


@router.message(Command("hint"))
@router.message(F.text == BTN_HINT)
async def cmd_hint(
    message: Message,
    state: FSMContext,
    db: QuestDatabase,
    config: Config,
) -> None:
    if not message.from_user:
        return

    current_state = await ensure_state_synced(message.from_user.id, state, db)
    if not current_state:
        await message.answer(MESSAGES["hint_not_started"])
        return

    if current_state == QuestStates.completed.state:
        await message.answer(MESSAGES["hint_completed"])
        return

    questions = build_questions(config)
    hint_text: str | None = None

    if current_state in STATE_TO_QUESTION:
        q_num = STATE_TO_QUESTION[current_state]
        hint_text = questions[q_num].hint
    elif current_state in STATE_HINTS:
        hint_text = STATE_HINTS[current_state]

    if not hint_text:
        hint_text = MESSAGES["hint_fallback"]

    hints_count = await db.increment_hints(message.from_user.id)
    await message.answer(
        MESSAGES["hint_format"].format(hints_count=hints_count, hint_text=hint_text)
    )


@router.message(Command("site"))
@router.message(F.text == BTN_SITE)
async def cmd_site(
    message: Message,
    state: FSMContext,
    db: QuestDatabase,
    config: Config,
) -> None:
    if not message.from_user:
        return

    await ensure_state_synced(message.from_user.id, state, db)
    progress = await db.get_progress(message.from_user.id)
    has_key = progress is not None and 2 in progress.questions_solved

    kb = web_app_inline(config)
    if not kb:
        await message.answer(MESSAGES["site_no_url"])
        return

    key_info = (
        MESSAGES["site_has_key"].format(site_access_key=config.site_access_key)
        if has_key
        else MESSAGES["site_no_key"]
    )
    await message.answer(MESSAGES["site_message"].format(key_info=key_info), reply_markup=kb)


@router.message(Command("timer"))
async def cmd_timer(message: Message, config: Config) -> None:
    await message.answer(format_countdown(config), reply_markup=countdown_refresh_inline())


@router.callback_query(F.data == "quest:refresh_timer")
async def cb_refresh_timer(callback: CallbackQuery, config: Config) -> None:
    if callback.message:
        try:
            await callback.message.edit_text(
                format_countdown(config),
                reply_markup=countdown_refresh_inline(),
            )
        except Exception:
            pass
    await callback.answer(MESSAGES["timer_refreshed"])
