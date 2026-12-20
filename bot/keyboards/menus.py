"""Клавиатуры для бота Operation: Santa's Firewall."""

from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    WebAppInfo,
)

from config import Config
from content import BUTTONS

BTN_HINT = BUTTONS["hint"]
BTN_STATUS = BUTTONS["status"]
BTN_SITE = BUTTONS["site"]


def main_reply_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_HINT), KeyboardButton(text=BTN_STATUS)],
            [KeyboardButton(text=BTN_SITE)],
        ],
        resize_keyboard=True,
        input_field_placeholder=BUTTONS["input_placeholder"],
    )


def start_quest_inline() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=BUTTONS["start_quest"], callback_data="quest:begin")]
        ]
    )


def web_app_inline(
    config: Config,
    section: str = "",
    label: str | None = None,
) -> InlineKeyboardMarkup | None:
    if not config.web_app_url:
        return None
    btn_label = label or BUTTONS["open_site_default"]
    base = config.web_app_url.rstrip("/")
    url = f"{base}/{section.lstrip('/')}" if section else f"{base}/"
    buttons = []
    if url.startswith("https://"):
        buttons.append([InlineKeyboardButton(text=f"📱 {btn_label} (Mini App)", web_app=WebAppInfo(url=url))])
    buttons.append([InlineKeyboardButton(text=f"💻 {btn_label} (в браузере для F12)", url=url)])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def countdown_refresh_inline() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=BUTTONS["refresh_timer"], callback_data="quest:refresh_timer")]
        ]
    )
