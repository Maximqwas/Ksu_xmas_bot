"""Общие команды: /start, /status, /hint, /site, /timer и восстановление сессии."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from config import Config
from db import QuestDatabase
from handlers.utils import (
    STAGE_LABELS,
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

# Маппинг состояния вопроса -> номер вопроса (для выдачи подсказки)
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
            f"🔄 <b>Сессия восстановлена, Агент {config.agent_name}!</b>\n\n"
            f"Текущий этап: <b>{stage_name}</b>\n"
            "Продолжай вводить ответ или флаг, либо нажми «💡 Нужна подсказка».",
            reply_markup=main_reply_keyboard(),
        )
        return

    welcome_text = (
        f"🎄🔐 <b>OPERATION: SANTA'S FIREWALL</b>\n"
        f"<i>// New Year 2027: Root Access — Дело о похищенном Оливье.exe</i>\n\n"
        f"Агент <b>{config.agent_name}</b>, поздравляем с успешным завершением обучения по кибербезопасности! 🎓✨\n\n"
        f"Твои навыки нужны прямо сейчас: неизвестный хакер (<b>Баг 2026 года / Grinch_0x26</b>) "
        f"зашифровал новогодние подарки, похитил рецепт Оливье и заблокировал доступ к <b>2027 году</b>.\n\n"
        f"🎯 <b>Твоя задача:</b>\n"
        f"• Пройти 7 уровней защиты (бот + секретный сайт)\n"
        f"• Ответить на <b>8 вопросов</b> (один из них — скрытый!)\n"
        f"• Найти все флаги формата <code>NY2027{{...}}</code>\n"
        f"• Вскрыть финальный сейф и получить главный ключ 🗝️\n\n"
        f"Готова спасти Новый год?"
    )

    await message.answer(welcome_text, reply_markup=main_reply_keyboard())
    await send_video_note_if_set(message, config.video_notes.intro)
    await message.answer(
        "Нажми кнопку ниже, чтобы запустить протокол авторизации 👇",
        reply_markup=start_quest_inline(),
    )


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
        await message.answer("Сначала начни квест командой /start 🚀")
        return

    if current_state == QuestStates.completed.state:
        await message.answer("🏆 Все уровни уже пройдены! Подсказки больше не нужны ✨")
        return

    questions = build_questions(config)
    hint_text: str | None = None

    if current_state in STATE_TO_QUESTION:
        q_num = STATE_TO_QUESTION[current_state]
        hint_text = questions[q_num].hint
    elif current_state in STATE_HINTS:
        hint_text = STATE_HINTS[current_state]

    if not hint_text:
        hint_text = "Проверь внимательно последнее сообщение бота или загляни в инструменты разработчика (F12)."

    hints_count = await db.increment_hints(message.from_user.id)
    await message.answer(
        f"💡 <b>Подсказка (использовано: {hints_count}):</b>\n\n{hint_text}"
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
        await message.answer(
            "🌐 Ссылка на сайт квеста ещё не задана в <code>WEB_APP_URL</code> файла <code>.env</code>.\n"
            "Задеплой папку <code>web/</code> на GitHub Pages / Vercel / Netlify и впиши URL в настройки!"
        )
        return

    key_info = (
        f"\n🔑 Твой ключ доступа к терминалу: <code>{config.site_access_key}</code>"
        if has_key
        else "\n🔒 Ключ доступа к терминалу откроется после ответов на первые 2 вопроса."
    )
    await message.answer(
        f"🌐 <b>Новогодний терминал Санты</b>\n"
        f"Для уровней с DevTools (F12) удобнее открыть сайт в браузере на ПК, "
        f"но базовый интерфейс работает и в Telegram Mini App.{key_info}",
        reply_markup=kb,
    )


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
    await callback.answer("Таймер обновлён ⏳")
