"""Точка входа Telegram-бота Operation: Santa's Firewall (aiogram 3)."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import Config, load_config
from content import MESSAGES
from db import QuestDatabase
from handlers import admin, common, quest


async def _midnight_delivery_watcher(bot: Bot, db: QuestDatabase, config: Config) -> None:
    """Фоновая задача: ровно после NEW_YEAR_TARGET автоматически отправляет главное письмо."""
    logger = logging.getLogger("midnight_watcher")
    while True:
        try:
            now = datetime.now(config.tz)
            if now >= config.new_year_target:
                pending_users = await db.get_completed_pending_midnight()
                for user_id in pending_users:
                    try:
                        await bot.send_message(
                            chat_id=user_id,
                            text=MESSAGES["midnight_love_letter"].format(
                                agent_name=config.agent_name
                            ),
                        )
                        await db.mark_midnight_sent(user_id)
                        logger.info("Новогоднее письмо доставлено пользователю %s", user_id)
                    except Exception as exc:
                        logger.warning(
                            "Не удалось отправить новогоднее письмо пользователю %s: %s",
                            user_id,
                            exc,
                        )
        except Exception as exc:
            logger.exception("Ошибка в фоновом проверщике таймера: %s", exc)
        await asyncio.sleep(5)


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
    watcher_task = asyncio.create_task(_midnight_delivery_watcher(bot, db, config))
    try:
        await dp.start_polling(bot)
    finally:
        watcher_task.cancel()


if __name__ == "__main__":
    asyncio.run(main())
