"""Вспомогательные функции для отправки видеокружочков, прогресса и таймера."""

from __future__ import annotations

import logging
from datetime import datetime

from aiogram.types import Message

from config import Config
from db import UserProgress

logger = logging.getLogger(__name__)

STAGE_LABELS: dict[str, str] = {
    "QuestStates:waiting_q1": "Блок 0 · Вопрос 1/8 (Авторизация)",
    "QuestStates:waiting_q2": "Блок 0 · Вопрос 2/8 (Архив классики)",
    "QuestStates:waiting_flag1": "Уровень 1 · Разведка / F12 и Base64 (Сайт)",
    "QuestStates:waiting_q3": "Уровень 2 · Вопрос 3/8 (Сетевой протокол)",
    "QuestStates:waiting_flag2": "Уровень 2 · Стеганография (Картинка-файл)",
    "QuestStates:waiting_q4": "Уровень 3 · Вопрос 4/8 (Новогодние традиции)",
    "QuestStates:waiting_flag3": "Уровень 3 · Криптография (Морзе + Цезарь)",
    "QuestStates:waiting_q5": "Уровень 4 · Вопрос 5/8 (OWASP / SQLi)",
    "QuestStates:waiting_flag4": "Уровень 4 · Панель администратора Санты (Сайт)",
    "QuestStates:waiting_q6": "Уровень 5 · Вопрос 6/8 (Веб-разведка)",
    "QuestStates:waiting_flag5": "Уровень 5 · Кабинет Санты (Cookie / LocalStorage)",
    "QuestStates:waiting_q7_trigger": "Уровень 6 · Скрытый чекпоинт (robots.txt / OSINT)",
    "QuestStates:waiting_q7": "Уровень 6 · 🔐 Скрытый вопрос 7/8",
    "QuestStates:waiting_q8": "Уровень 6 · Финальный вопрос 8/8",
    "QuestStates:waiting_final_code": "Уровень 7 · Финальный босс (ZIP-архив)",
    "QuestStates:completed": "🏆 Миссия выполнена! Root Access 2027 получен",
}


async def send_video_note_if_set(message: Message, file_id: str, fallback_note: str | None = None) -> None:
    """Отправляет видеокружочек по file_id, если он задан в .env."""
    if not file_id:
        if fallback_note:
            await message.answer(fallback_note)
        return
    try:
        await message.answer_video_note(video_note=file_id)
    except Exception as exc:
        logger.warning("Не удалось отправить video_note (%s): %s", file_id[:16], exc)
        if fallback_note:
            await message.answer(fallback_note)


def format_progress_bar(done: int, total: int, length: int = 8) -> str:
    filled = round((done / total) * length) if total else 0
    filled = max(0, min(length, filled))
    return "🟩" * filled + "⬛" * (length - filled)


def format_status_text(progress: UserProgress | None, config: Config) -> str:
    if progress is None:
        return (
            f"🕵️‍♀️ <b>Агент {config.agent_name}</b>\n"
            "Миссия ещё не начата. Нажми /start, чтобы запустить операцию!"
        )

    q_count = len(progress.questions_solved)
    f_count = len([f for f in progress.flags_found if f.startswith("flag_")])
    q_bar = format_progress_bar(q_count, 8, 8)
    f_bar = format_progress_bar(f_count, 5, 5)
    stage_name = STAGE_LABELS.get(progress.current_state, progress.current_state)

    return (
        f"🕵️‍♀️ <b>Досье агента: {config.agent_name}</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"📍 <b>Текущий этап:</b>\n{stage_name}\n\n"
        f"❓ <b>Вопросы:</b> {q_count}/8  {q_bar}\n"
        f"🚩 <b>Флаги NY2027:</b> {f_count}/5  {f_bar}\n"
        f"💡 <b>Подсказок использовано:</b> {progress.hints_used}\n"
        f"━━━━━━━━━━━━━━━━━━"
    )


def format_countdown(config: Config) -> str:
    now = datetime.now(config.tz)
    delta = config.new_year_target - now
    total_seconds = int(delta.total_seconds())
    target_fmt = config.new_year_target.strftime("%d.%m.%Y %H:%M:%S")

    if total_seconds <= 0:
        return (
            "🎆🥂 <b>С НОВЫМ 2027 ГОДОМ!</b> 🥂🎆\n\n"
            "Доступ <code>root@2027</code> полностью открыт! "
            "Пусть этот год будет полон счастья, любви и ярких побед ❤️🎄"
        )

    days, rem = divmod(total_seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, seconds = divmod(rem, 60)

    return (
        f"⏳ <b>Обратный отсчёт до Нового года ({target_fmt} UTC+{config.timezone_offset_hours}):</b>\n\n"
        f"🗓 <b>{days} дн.</b>  <code>{hours:02d}:{minutes:02d}:{seconds:02d}</code>\n\n"
        f"<i>Файрвол Санты снят. Подарки разблокированы. Ждём бой курантов! 🎄✨</i>"
    )
