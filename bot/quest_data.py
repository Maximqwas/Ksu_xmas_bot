"""Логика загрузки вопросов/подсказок из bot/content.py и проверки ответов."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from config import BOT_DIR, Config
from content import FLAG_HINTS, QUESTIONS

STATE_HINTS: dict[str, str] = FLAG_HINTS


@dataclass(frozen=True)
class QuestionItem:
    number: int
    title: str
    prompt: str
    accepted_answers: tuple[str, ...]
    hint: str
    success_comment: str
    allow_substring: bool = False
    image: Path | None = None
    send_as_file: bool = False


def normalize_text(text: str) -> str:
    """Нормализует ввод пользователя для гибкой проверки ответов."""
    cleaned = text.strip().lower().replace("ё", "е")
    cleaned = re.sub(r"[^\w\s\-]", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned


def is_answer_valid(
    user_text: str,
    accepted: tuple[str, ...] | list[str],
    allow_substring: bool = False,
) -> bool:
    norm_user = normalize_text(user_text)
    if not norm_user:
        return False
    norm_accepted = [normalize_text(ans) for ans in accepted]
    if norm_user in norm_accepted:
        return True
    if allow_substring:
        return any(ans and ans in norm_user for ans in norm_accepted)
    return False


def is_flag_valid(user_text: str, expected_flag: str, case_sensitive: bool = False) -> bool:
    cleaned = user_text.strip()
    if case_sensitive:
        return cleaned == expected_flag.strip()
    return cleaned.lower() == expected_flag.strip().lower()


def build_questions(config: Config) -> dict[int, QuestionItem]:
    """Собирает все 8 вопросов из bot/content.py (с учётом Q7_VALID_ANSWERS из .env)."""
    result: dict[int, QuestionItem] = {}
    for num, raw in QUESTIONS.items():
        answers = list(raw.get("answers", []))
        if num == 7 and config.q7_valid_answers:
            # Объединяем варианты из content.py и .env без дубликатов
            answers = list(dict.fromkeys([*config.q7_valid_answers, *answers]))
        raw_image = raw.get("image")
        image_path: Path | None = None
        if raw_image:
            p = Path(str(raw_image))
            image_path = p if p.is_absolute() else (BOT_DIR / p)

        result[num] = QuestionItem(
            number=num,
            title=raw["title"],
            prompt=raw["prompt"],
            accepted_answers=tuple(answers),
            hint=raw["hint"],
            success_comment=raw["success"],
            allow_substring=bool(raw.get("allow_substring", False)),
            image=image_path,
            send_as_file=bool(raw.get("send_as_file", False)),
        )
    return result
