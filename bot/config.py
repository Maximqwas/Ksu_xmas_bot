"""Конфигурация бота Operation: Santa's Firewall (New Year 2027: Root Access)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv

from answers import KEYS_AND_FLAGS, QUESTION_ANSWERS

BOT_DIR = Path(__file__).resolve().parent
load_dotenv(BOT_DIR / ".env")
# Также поддерживаем .env в корне репозитория
load_dotenv(BOT_DIR.parent / ".env")


def _parse_int_list(raw: str) -> set[int]:
    result: set[int] = set()
    for part in raw.split(","):
        part = part.strip()
        if part.isdigit():
            result.add(int(part))
    return result


def _parse_str_list(raw: str) -> list[str]:
    return [item.strip().lower() for item in raw.split(",") if item.strip()]


def _resolve_path(raw: str, default_rel: str) -> Path:
    value = raw.strip() or default_rel
    path = Path(value)
    if not path.is_absolute():
        path = BOT_DIR / path
    return path


@dataclass(frozen=True)
class VideoNotesConfig:
    intro: str = ""
    level2: str = ""
    level3: str = ""
    level4: str = ""
    level5: str = ""
    level6: str = ""
    final_boss: str = ""
    finale: str = ""


@dataclass(frozen=True)
class FlagsConfig:
    level1: str
    level2: str
    level3: str
    level4: str
    level5: str


@dataclass(frozen=True)
class Config:
    bot_token: str
    admin_ids: set[int]
    agent_name: str
    web_app_url: str
    new_year_target: datetime
    timezone_offset_hours: int
    site_access_key: str
    flags: FlagsConfig
    hidden_q7_trigger: str
    q7_valid_answers: list[str]
    zip_password: str
    final_master_code: str
    video_notes: VideoNotesConfig
    db_path: Path
    stego_image_path: Path
    final_zip_path: Path

    @property
    def tz(self) -> timezone:
        return timezone(timedelta(hours=self.timezone_offset_hours))


def load_config() -> Config:
    bot_token = os.getenv("BOT_TOKEN", "").strip()
    if not bot_token:
        raise RuntimeError(
            "BOT_TOKEN не задан! Скопируйте bot/.env.example в bot/.env и впишите токен от @BotFather."
        )

    tz_offset = int(os.getenv("TIMEZONE_OFFSET_HOURS", "3"))
    tz = timezone(timedelta(hours=tz_offset))
    target_str = os.getenv("NEW_YEAR_TARGET", "2027-01-01 00:00:00").strip()
    target_dt = datetime.strptime(target_str, "%Y-%m-%d %H:%M:%S").replace(tzinfo=tz)

    q7_answers = [ans.strip().lower() for ans in QUESTION_ANSWERS.get(7, []) if ans.strip()]

    return Config(
        bot_token=bot_token,
        admin_ids=_parse_int_list(os.getenv("ADMIN_IDS", "")),
        agent_name=os.getenv("AGENT_NAME", "Ксюша").strip() or "Агент",
        web_app_url=os.getenv("WEB_APP_URL", "").strip(),
        new_year_target=target_dt,
        timezone_offset_hours=tz_offset,
        site_access_key=KEYS_AND_FLAGS["site_access_key"].strip(),
        flags=FlagsConfig(
            level1=KEYS_AND_FLAGS["flag_level1"].strip(),
            level2=KEYS_AND_FLAGS["flag_level2"].strip(),
            level3=KEYS_AND_FLAGS["flag_level3"].strip(),
            level4=KEYS_AND_FLAGS["flag_level4"].strip(),
            level5=KEYS_AND_FLAGS["flag_level5"].strip(),
        ),
        hidden_q7_trigger=KEYS_AND_FLAGS["hidden_q7_trigger"].strip(),
        q7_valid_answers=q7_answers,
        zip_password=KEYS_AND_FLAGS["zip_password"].strip(),
        final_master_code=KEYS_AND_FLAGS["final_master_code"].strip(),
        video_notes=VideoNotesConfig(
            intro=os.getenv("VIDEO_NOTE_INTRO", "").strip(),
            level2=os.getenv("VIDEO_NOTE_LEVEL2", "").strip(),
            level3=os.getenv("VIDEO_NOTE_LEVEL3", "").strip(),
            level4=os.getenv("VIDEO_NOTE_LEVEL4", "").strip(),
            level5=os.getenv("VIDEO_NOTE_LEVEL5", "").strip(),
            level6=os.getenv("VIDEO_NOTE_LEVEL6", "").strip(),
            final_boss=os.getenv("VIDEO_NOTE_FINAL_BOSS", "").strip(),
            finale=os.getenv("VIDEO_NOTE_FINALE", "").strip(),
        ),
        db_path=_resolve_path(os.getenv("DB_PATH", ""), "data/quest_progress.db"),
        stego_image_path=_resolve_path(
            os.getenv("STEGO_IMAGE_PATH", ""), "assets/santa_firewall_clue.png"
        ),
        final_zip_path=_resolve_path(
            os.getenv("FINAL_ZIP_PATH", ""), "assets/gift_2027_encrypted.zip"
        ),
    )
