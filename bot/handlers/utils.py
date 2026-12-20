"""Вспомогательные функции для отправки видеокружочков, прогресса и таймера."""

from __future__ import annotations

import logging
from datetime import datetime

from aiogram.types import FSInputFile, Message

from config import Config
from content import MESSAGES, STAGE_LABELS
from db import UserProgress
from quest_data import QuestionItem

logger = logging.getLogger(__name__)


async def send_question(
    message: Message,
    question: QuestionItem,
    text: str | None = None,
    reply_markup=None,
) -> None:
    """Отправляет текст вопроса и (если задано поле image в content.py) картинку или файл."""
    body = text if text is not None else question.prompt
    await message.answer(body, reply_markup=reply_markup)

    if not question.image:
        return

    if not question.image.exists():
        logger.warning("Картинка к вопросу %s не найдена: %s", question.number, question.image)
        return

    media = FSInputFile(question.image)
    if question.send_as_file:
        await message.answer_document(
            document=media,
            caption=f"📎 Вложение к вопросу {question.number}/8 (отправлено без сжатия).",
        )
    else:
        await message.answer_photo(photo=media)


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
        return MESSAGES["status_not_started"].format(agent_name=config.agent_name)

    q_count = len(progress.questions_solved)
    f_count = len([f for f in progress.flags_found if f.startswith("flag_")])
    q_bar = format_progress_bar(q_count, 8, 8)
    f_bar = format_progress_bar(f_count, 5, 5)
    stage_name = STAGE_LABELS.get(progress.current_state, progress.current_state)

    return MESSAGES["status_card"].format(
        agent_name=config.agent_name,
        stage_name=stage_name,
        q_count=q_count,
        q_bar=q_bar,
        f_count=f_count,
        f_bar=f_bar,
        hints_used=progress.hints_used,
    )


def format_countdown(config: Config) -> str:
    now = datetime.now(config.tz)
    delta = config.new_year_target - now
    total_seconds = int(delta.total_seconds())
    target_fmt = config.new_year_target.strftime("%d.%m.%Y %H:%M:%S")

    if total_seconds <= 0:
        return MESSAGES["countdown_finished"]

    days, rem = divmod(total_seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, seconds = divmod(rem, 60)

    return MESSAGES["countdown_active"].format(
        target_fmt=target_fmt,
        tz_offset=config.timezone_offset_hours,
        days=days,
        hours=hours,
        minutes=minutes,
        seconds=seconds,
    )
