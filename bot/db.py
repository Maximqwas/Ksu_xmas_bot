"""Асинхронное хранилище прогресса игроков на SQLite."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import aiosqlite


@dataclass
class UserProgress:
    user_id: int
    current_state: str
    questions_solved: list[int]
    flags_found: list[str]
    hints_used: int
    started_at: str
    completed_at: str | None


class QuestDatabase:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    async def init(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS user_progress (
                    user_id INTEGER PRIMARY KEY,
                    current_state TEXT NOT NULL,
                    questions_solved TEXT NOT NULL DEFAULT '[]',
                    flags_found TEXT NOT NULL DEFAULT '[]',
                    hints_used INTEGER NOT NULL DEFAULT 0,
                    started_at TEXT NOT NULL,
                    completed_at TEXT,
                    midnight_sent INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            # Мягкая миграция для уже созданной базы данных
            try:
                await db.execute(
                    "ALTER TABLE user_progress ADD COLUMN midnight_sent INTEGER NOT NULL DEFAULT 0"
                )
            except aiosqlite.OperationalError:
                pass
            await db.commit()

    async def get_progress(self, user_id: int) -> UserProgress | None:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM user_progress WHERE user_id = ?", (user_id,)
            ) as cursor:
                row = await cursor.fetchone()
                if row is None:
                    return None
                return UserProgress(
                    user_id=row["user_id"],
                    current_state=row["current_state"],
                    questions_solved=json.loads(row["questions_solved"]),
                    flags_found=json.loads(row["flags_found"]),
                    hints_used=row["hints_used"],
                    started_at=row["started_at"],
                    completed_at=row["completed_at"],
                )

    async def upsert_user(self, user_id: int, state: str) -> UserProgress:
        existing = await self.get_progress(user_id)
        if existing:
            await self.set_state(user_id, state)
            existing.current_state = state
            return existing

        now = datetime.now(timezone.utc).isoformat()
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO user_progress (
                    user_id, current_state, questions_solved, flags_found, hints_used, started_at
                )
                VALUES (?, ?, '[]', '[]', 0, ?)
                """,
                (user_id, state, now),
            )
            await db.commit()
        return UserProgress(
            user_id=user_id,
            current_state=state,
            questions_solved=[],
            flags_found=[],
            hints_used=0,
            started_at=now,
            completed_at=None,
        )

    async def set_state(self, user_id: int, state: str) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE user_progress SET current_state = ? WHERE user_id = ?",
                (state, user_id),
            )
            await db.commit()

    async def mark_question_solved(self, user_id: int, question_num: int, next_state: str) -> UserProgress:
        progress = await self.get_progress(user_id)
        if progress is None:
            progress = await self.upsert_user(user_id, next_state)

        solved = sorted(set(progress.questions_solved) | {question_num})
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                UPDATE user_progress
                SET questions_solved = ?, current_state = ?
                WHERE user_id = ?
                """,
                (json.dumps(solved), next_state, user_id),
            )
            await db.commit()
        progress.questions_solved = solved
        progress.current_state = next_state
        return progress

    async def mark_flag_found(self, user_id: int, flag_key: str, next_state: str) -> UserProgress:
        progress = await self.get_progress(user_id)
        if progress is None:
            progress = await self.upsert_user(user_id, next_state)

        flags = list(dict.fromkeys([*progress.flags_found, flag_key]))
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                UPDATE user_progress
                SET flags_found = ?, current_state = ?
                WHERE user_id = ?
                """,
                (json.dumps(flags), next_state, user_id),
            )
            await db.commit()
        progress.flags_found = flags
        progress.current_state = next_state
        return progress

    async def increment_hints(self, user_id: int) -> int:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE user_progress SET hints_used = hints_used + 1 WHERE user_id = ?",
                (user_id,),
            )
            await db.commit()
            async with db.execute(
                "SELECT hints_used FROM user_progress WHERE user_id = ?", (user_id,)
            ) as cursor:
                row = await cursor.fetchone()
                return int(row[0]) if row else 0

    async def mark_completed(self, user_id: int, completed_state: str) -> UserProgress:
        now = datetime.now(timezone.utc).isoformat()
        progress = await self.get_progress(user_id)
        if progress is None:
            progress = await self.upsert_user(user_id, completed_state)

        flags = list(dict.fromkeys([*progress.flags_found, "master_code"]))
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                UPDATE user_progress
                SET flags_found = ?, current_state = ?, completed_at = ?
                WHERE user_id = ?
                """,
                (json.dumps(flags), completed_state, now, user_id),
            )
            await db.commit()
        progress.flags_found = flags
        progress.current_state = completed_state
        progress.completed_at = now
        return progress

    async def get_completed_pending_midnight(self) -> list[int]:
        """Возвращает user_id игроков, завершивших квест и ещё не получивших письмо в полночь."""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                """
                SELECT user_id FROM user_progress
                WHERE completed_at IS NOT NULL AND midnight_sent = 0
                """
            ) as cursor:
                rows = await cursor.fetchall()
                return [int(row[0]) for row in rows]

    async def mark_midnight_sent(self, user_id: int) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE user_progress SET midnight_sent = 1 WHERE user_id = ?",
                (user_id,),
            )
            await db.commit()

    async def reset_user(self, user_id: int) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM user_progress WHERE user_id = ?", (user_id,))
            await db.commit()
