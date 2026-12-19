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

BTN_HINT = "💡 Нужна подсказка"
BTN_STATUS = "📊 Прогресс"
BTN_SITE = "🌐 Открыть сайт квеста"


def main_reply_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_HINT), KeyboardButton(text=BTN_STATUS)],
            [KeyboardButton(text=BTN_SITE)],
        ],
        resize_keyboard=True,
        input_field_placeholder="Введи ответ, флаг NY2027{...} или код...",
    )


def start_quest_inline() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🚀 Начать миссию (Вопрос 1/8)", callback_data="quest:begin")]
        ]
    )


def web_app_inline(config: Config, section: str = "", label: str = "🌐 Открыть терминал Санты") -> InlineKeyboardMarkup | None:
    if not config.web_app_url:
        return None
    base = config.web_app_url.rstrip("/")
    url = f"{base}/{section.lstrip('/')}" if section else f"{base}/"
    buttons = []
    if url.startswith("https://"):
        buttons.append([InlineKeyboardButton(text=f"📱 {label} (Mini App)", web_app=WebAppInfo(url=url))])
    buttons.append([InlineKeyboardButton(text=f"💻 {label} (в браузере для F12)", url=url)])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def countdown_refresh_inline() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⏳ Обновить таймер до 2027", callback_data="quest:refresh_timer")]
        ]
    )
