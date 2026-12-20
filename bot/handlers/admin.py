"""Админ-команды: /get_id для быстрого получения file_id кружочков и /reset."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from config import Config
from db import QuestDatabase
from handlers.utils import send_question
from quest_data import build_questions
from states import AdminStates, QuestStates

router = Router(name="admin")

QUESTION_STATES = {
    1: QuestStates.waiting_q1,
    2: QuestStates.waiting_q2,
    3: QuestStates.waiting_q3,
    4: QuestStates.waiting_q4,
    5: QuestStates.waiting_q5,
    6: QuestStates.waiting_q6,
    7: QuestStates.waiting_q7,
    8: QuestStates.waiting_q8,
}


def _is_admin(user_id: int, config: Config) -> bool:
    # Если ADMIN_IDS не указан в .env, разрешаем команду для первоначальной настройки
    if not config.admin_ids:
        return True
    return user_id in config.admin_ids


def _extract_media_info(msg: Message) -> tuple[str, str] | None:
    if msg.video_note:
        return "video_note (Видеокружочек)", msg.video_note.file_id
    if msg.photo:
        return "photo (Фото)", msg.photo[-1].file_id
    if msg.document:
        return f"document ({msg.document.file_name or 'Файл'})", msg.document.file_id
    if msg.video:
        return "video (Видео)", msg.video.file_id
    if msg.voice:
        return "voice (Голосовое)", msg.voice.file_id
    if msg.audio:
        return "audio (Аудио)", msg.audio.file_id
    if msg.sticker:
        return "sticker (Стикер)", msg.sticker.file_id
    return None


@router.message(Command("get_id"))
async def cmd_get_id(message: Message, state: FSMContext, config: Config) -> None:
    if not message.from_user or not _is_admin(message.from_user.id, config):
        await message.answer("⛔ Команда доступна только администратору квеста.")
        return

    # Вариант 1: команда отправлена ответом (reply) на кружочек или файл
    if message.reply_to_message:
        info = _extract_media_info(message.reply_to_message)
        if info:
            media_type, file_id = info
            await message.answer(
                f"🆔 <b>Тип:</b> {media_type}\n"
                f"<b>FILE_ID:</b>\n<code>{file_id}</code>\n\n"
                f"Вставь это значение в <code>bot/.env</code> (например, <code>VIDEO_NOTE_INTRO={file_id}</code>).\n"
                f"Твой Telegram User ID: <code>{message.from_user.id}</code>"
            )
            return

    # Вариант 2: ждём следующее медиасообщение, сохраняя текущее состояние квеста
    prev_state = await state.get_state()
    await state.update_data(_prev_state_before_get_id=prev_state)
    await state.set_state(AdminStates.waiting_media_for_id)
    await message.answer(
        "🎥 Отправь мне сейчас <b>видеокружочек</b> (или перешли его / отправь фото или файл), "
        "и я верну его <code>FILE_ID</code>.\n\n"
        f"💡 Твой Telegram User ID (для <code>ADMIN_IDS</code>): <code>{message.from_user.id}</code>\n"
        "Для отмены отправь /cancel."
    )


@router.message(AdminStates.waiting_media_for_id, Command("cancel"))
async def cmd_cancel_get_id(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    prev_state = data.get("_prev_state_before_get_id")
    await state.set_state(prev_state)
    await message.answer("✅ Режим получения FILE_ID отменён.")


@router.message(AdminStates.waiting_media_for_id)
async def handle_media_for_id(message: Message, state: FSMContext) -> None:
    info = _extract_media_info(message)
    if not info:
        await message.answer(
            "Не вижу медиа в этом сообщении. Отправь видеокружочек, фото, видео или файл "
            "(либо /cancel для выхода)."
        )
        return

    media_type, file_id = info
    data = await state.get_data()
    prev_state = data.get("_prev_state_before_get_id")
    await state.set_state(prev_state)

    await message.answer(
        f"✅ <b>Готово!</b>\n"
        f"🆔 <b>Тип:</b> {media_type}\n"
        f"<b>FILE_ID:</b>\n<code>{file_id}</code>\n\n"
        "Скопируй и вставь в <code>bot/.env</code> в нужную переменную "
        "(<code>VIDEO_NOTE_INTRO</code>, <code>VIDEO_NOTE_LEVEL2</code> и т.д.)."
    )


@router.message(Command("reset"))
async def cmd_reset(message: Message, state: FSMContext, db: QuestDatabase, config: Config) -> None:
    if not message.from_user or not _is_admin(message.from_user.id, config):
        await message.answer("⛔ Команда /reset доступна только администратору.")
        return

    await db.reset_user(message.from_user.id)
    await state.clear()
    await message.answer(
        "♻️ Прогресс квеста полностью сброшен. Отправь /start, чтобы пройти заново."
    )


@router.message(Command("q"))
async def cmd_jump_question(
    message: Message,
    state: FSMContext,
    db: QuestDatabase,
    config: Config,
) -> None:
    """Админ-команда: перейти сразу к любому вопросу 1..8 для тестирования (например, /q 6)."""
    if not message.from_user or not _is_admin(message.from_user.id, config):
        await message.answer("⛔ Команда /q доступна только администратору.")
        return

    parts = (message.text or "").split()
    if len(parts) < 2 or not parts[1].isdigit() or int(parts[1]) not in QUESTION_STATES:
        await message.answer(
            "🛠️ Использование: <code>/q 6</code> (укажи номер вопроса от 1 до 8)."
        )
        return

    q_num = int(parts[1])
    target_state = QUESTION_STATES[q_num]
    await db.upsert_user(message.from_user.id, target_state.state)
    await state.set_state(target_state)

    questions = build_questions(config)
    await message.answer(f"🛠️ <i>[Админ-тест] Переход сразу к вопросу {q_num}/8:</i>")
    await send_question(message, questions[q_num])
