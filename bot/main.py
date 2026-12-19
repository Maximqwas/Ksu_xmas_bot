"""Точка входа Telegram-бота Operation: Santa's Firewall (aiogram 3)."""

from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import load_config
from db import QuestDatabase
from handlers import admin, common, quest


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )
    logger = logging.getLogger(__name__)

    config = load_config()
    db = QuestDatabase(config.db_path)
    await db.init()

    bot = Bot(
        token=config.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())

    # Передаём зависимости во все хендлеры через workflow_data
    dp["config"] = config
    dp["db"] = db

    # Порядок роутеров важен: админ -> общие команды -> игровой FSM
    dp.include_router(admin.router)
    dp.include_router(common.router)
    dp.include_router(quest.router)

    logger.info(
        "Запуск бота Operation: Santa's Firewall для агента %s...",
        config.agent_name,
    )
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
