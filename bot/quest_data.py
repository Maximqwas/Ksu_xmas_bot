"""Тексты, 8 вопросов, подсказки и проверка ответов для CTF-квеста.

Чтобы отредактировать вопросы или допустимые ответы, просто измените словарь QUESTIONS ниже.
Ответы на 7-й скрытый вопрос также можно задавать прямо в файле .env (Q7_VALID_ANSWERS).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from config import Config


@dataclass(frozen=True)
class QuestionItem:
    number: int
    title: str
    prompt: str
    accepted_answers: tuple[str, ...]
    hint: str
    success_comment: str
    # Если True — достаточно, чтобы любая из фраз в accepted_answers входила в ответ
    allow_substring: bool = False


def normalize_text(text: str) -> str:
    """Нормализует ввод пользователя для гибкой проверки ответов."""
    cleaned = text.strip().lower().replace("ё", "е")
    cleaned = re.sub(r"[^\w\s\-]", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned


def is_answer_valid(user_text: str, accepted: tuple[str, ...] | list[str], allow_substring: bool = False) -> bool:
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
    """Возвращает словарь всех 8 вопросов квеста."""
    return {
        1: QuestionItem(
            number=1,
            title="Вопрос 1/8 · Авторизация в резиденции Санты",
            prompt=(
                "🦌 <b>Вопрос 1 из 8:</b>\n"
                "Для калибровки новогоднего файрвола назови имя самого известного "
                "оленя Санты — того самого, с красным светящимся носом."
            ),
            accepted_answers=("рудольф", "rudolph", "rudolf", "олень рудольф"),
            hint="Его имя начинается на «Р» — именно он освещает дорогу упряжке Санты в тумане 🦌🔴",
            success_comment="Верно! Рудольф подтвердил твой сертификат безопасности.",
        ),
        2: QuestionItem(
            number=2,
            title="Вопрос 2/8 · Архив классики",
            prompt=(
                "👻 <b>Вопрос 2 из 8:</b>\n"
                "Какого из трёх рождественских духов больше всего боялся "
                "Эбенезер Скрудж в «Рождественской истории» Чарльза Диккенса?"
            ),
            accepted_answers=(
                "дух будущего рождества",
                "духа будущего рождества",
                "призрак будущего рождества",
                "призрака будущего рождества",
                "дух грядущего рождества",
                "духа грядущего рождества",
                "будущего рождества",
                "грядущего рождества",
                "будущего",
                "третьего",
                "третий",
                "ghost of christmas yet to come",
                "christmas yet to come",
                "future",
            ),
            hint=(
                "В сказке к Скруджу приходили духи Прошлого, Настоящего и... "
                "того, что ещё не наступило ⏳"
            ),
            success_comment="Точно в цель! Дух Будущего Рождества одобряет твои знания.",
            allow_substring=True,
        ),
        3: QuestionItem(
            number=3,
            title="Вопрос 3/8 · Сетевой протокол Санты",
            prompt=(
                "🖥️ <b>Вопрос 3 из 8:</b>\n"
                "Баг 2026 года перехватил файл с подарками. Прежде чем вскрывать артефакт, "
                "подтверди квалификацию: какой стандартный TCP-порт использует протокол <b>SSH</b>, "
                "по которому Санта подключается к серверу подарков?"
            ),
            accepted_answers=("22", "порт 22", "tcp 22", "22 порт", "двадцать два"),
            hint="Это двузначное число из двух одинаковых цифр, чуть больше 20 😉",
            success_comment="Отлично! Порт 22 открыт (запомни это число — оно пригодится в финале!).",
        ),
        4: QuestionItem(
            number=4,
            title="Вопрос 4/8 · Корни новогодних традиций",
            prompt=(
                "🎄 <b>Вопрос 4 из 8:</b>\n"
                "Перед расшифровкой перехваченной переписки ответь: в какой стране в XVI веке "
                "впервые появилась традиция наряжать рождественскую ёлку?"
            ),
            accepted_answers=("германия", "в германии", "германии", "germany"),
            hint="Европейская страна, откуда родом Щелкунчик и рождественские ярмарки 🇩🇪",
            success_comment="Правильно! Германия. Переходим к криптоанализу перехваченного канала.",
        ),
        5: QuestionItem(
            number=5,
            title="Вопрос 5/8 · Уязвимость веб-приложений",
            prompt=(
                "💉 <b>Вопрос 5 из 8:</b>\n"
                "Мы добрались до «Панели администратора Санты» на сайте. "
                "Как называется классическая уязвимость из OWASP Top 10, позволяющая "
                "внедрить произвольный SQL-код через поле логина и обойти авторизацию?"
            ),
            accepted_answers=(
                "sql injection",
                "sql-инъекция",
                "sql инъекция",
                "sqli",
                "инъекция sql",
                "sql-injection",
                "скуль инъекция",
            ),
            hint="Три буквы названия языка баз данных + слово «инъекция» (или сокращённо SQLi) 💉",
            success_comment="Верно! SQL-инъекция. Пора применить теорию на практике в панели Санты!",
            allow_substring=True,
        ),
        6: QuestionItem(
            number=6,
            title="Вопрос 6/8 · Веб-разведка",
            prompt=(
                "🤖 <b>Вопрос 6 из 8:</b>\n"
                "Какой текстовый файл в корне веб-сайта указывает поисковым роботам, "
                "какие разделы не нужно индексировать (и куда первым делом заглядывают пентестеры)?"
            ),
            accepted_answers=("robots.txt", "robotstxt", "robots", "/robots.txt"),
            hint="Начинается со слова «роботы» по-английски, расширение .txt 🤖",
            success_comment="Точно! robots.txt. Не забудь заглянуть туда на сайте квеста 😉",
        ),
        7: QuestionItem(
            number=7,
            title="Вопрос 7/8 · 🔐 Скрытый протокол сердца",
            prompt=(
                "❤️ <b>СЕКРЕТНЫЙ ВОПРОС 7 из 8 (Пасхалка разблокирована!):</b>\n"
                "Ты нашла скрытый триггер в секретном разделе! Файрвол запрашивает "
                "личную биометрию отношений:\n\n"
                "<i>Сколько лет мы уже встречаемся?</i>"
            ),
            accepted_answers=tuple(config.q7_valid_answers),
            hint=(
                "Подсказка спрятана в нашем сердце (и в файле /secret-gift-2027/ на сайте) ❤️ "
                "Можно написать просто цифрой или словами, например «3 года»."
            ),
            success_comment="Дааа! ❤️ Самый важный ключ принят (запомни эту цифру для финала!).",
        ),
        8: QuestionItem(
            number=8,
            title="Вопрос 8/8 · Финальная аттестация агента",
            prompt=(
                "🛡️ <b>ФИНАЛЬНЫЙ ВОПРОС 8 из 8:</b>\n"
                "Последний рубеж перед главным сейфом 2027 года! "
                "Назови три кита информационной безопасности — <b>триаду CIA</b> "
                "(можно написать по-русски или по-английски, целиком или хотя бы один из принципов)."
            ),
            accepted_answers=(
                "конфиденциальность целостность доступность",
                "confidentiality integrity availability",
                "конфиденциальность",
                "целостность",
                "доступность",
                "confidentiality",
                "integrity",
                "availability",
            ),
            hint="C — Confidentiality (Конфиденциальность), I — Integrity (Целостность), A — ... 🛡️",
            success_comment="Блестяще! Триада CIA подтверждена. Все 8 из 8 вопросов пройдены!",
            allow_substring=True,
        ),
    }


# Подсказки для этапов ввода флагов и триггеров (по имени FSM-состояния)
STATE_HINTS: dict[str, str] = {
    "QuestStates:waiting_flag1": (
        "🔍 Открой сайт квеста на компьютере, нажми <b>F12</b> (Инструменты разработчика) → "
        "вкладка <b>Elements / Исходный код</b>. Найди HTML-комментарий со строкой в <b>Base64</b> "
        "(начинается на <code>TlkyMDI3...</code>) и декодируй её в терминале на сайте или в любом Base64-декодере."
    ),
    "QuestStates:waiting_flag2": (
        "🖼️ Скачай картинку <b>как файл</b> (без сжатия) и проверь её метаданные или хвост файла!\n"
        "• На Windows/Linux: открой файл в Блокноте и пролистай в самый конец, либо выполни "
        "<code>strings santa_firewall_clue.png | grep NY2027</code> / <code>exiftool santa_firewall_clue.png</code>."
    ),
    "QuestStates:waiting_flag3": (
        "🔐 Разбери перехват на две части:\n"
        "1) <b>Азбука Морзе из эмодзи:</b> <code>💡</code> = точка (<code>.</code>), <code>⚫</code> = тире (<code>-</code>), "
        "<code>/</code> = разделитель букв.\n"
        "2) <b>Шифр Цезаря (ROT+3):</b> сдвинь каждую латинскую букву на 3 позиции назад по алфавиту (F→C, U→R...).\n"
        "Собери флаг в формате <code>NY2027{СЛОВО1_СЛОВО2}</code>."
    ),
    "QuestStates:waiting_flag4": (
        "💉 Перейди на сайте в раздел <b>«Панель администратора Санты»</b>. "
        "В поле логина введи классический payload для SQL-инъекции, например: "
        "<code>' OR 1=1 --</code> (пароль может быть любым)."
    ),
    "QuestStates:waiting_flag5": (
        "🍪 Открой на сайте раздел <b>«Кабинет Санты»</b>, нажми <b>F12</b> → вкладка "
        "<b>Application (Приложение)</b> → <b>Local Storage</b> (поменяй <code>is_admin</code> на <code>true</code>) "
        "или <b>Cookies</b> (поменяй <code>role</code> на <code>admin</code>), затем нажми «Проверить доступ»."
    ),
    "QuestStates:waiting_q7_trigger": (
        "🕵️‍♀️ Открой <code>/robots.txt</code> на сайте квеста, найди скрытый путь "
        "<code>/secret-gift-2027/</code> и перейди туда. Внимательно изучи страницу (и кнопку/консоль), "
        "чтобы получить секретный триггер-код вида <code>HEARTBEAT_...</code> и отправь его сюда."
    ),
    "QuestStates:waiting_final_code": (
        "📦 Пароль от ZIP-архива собирается по формуле:\n"
        "<code>[Первое слово ключа сайта]-[Порт SSH]-[Число лет вместе]</code>\n"
        "Например: <code>OLIVIE-22-3</code>. Распакуй архив, открой сертификат внутри и пришли мне "
        "финальный мастер-код вида <code>MASTER-NY2027-...</code>!"
    ),
}
