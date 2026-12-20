# 🎄🔐 Operation: Santa's Firewall // New Year 2027: Root Access

Интерактивный новогодний CTF-квест по кибербезопасности, объединяющий **Telegram-бота (`aiogram 3`, Python 3.11+)** и **статический веб-сайт (`HTML/CSS/JS`)**, готовый к деплою на GitHub Pages / Vercel / Netlify и открытию как Telegram Mini App.

---

## 🗺️ Сценарий квеста (7 уровней + 8 вопросов)

| Этап | Площадка | Задание / Механика | Ответ / Флаг по умолчанию |
|---|---|---|---|
| **Старт** | Telegram | Приветствие + видеокружочек + **Вопросы 1–2** (Рудольф, Дух Будущего Рождества) | Открывает ключ сайта `OLIVIE-2027` |
| **Уровень 1** | Сайт | Новогодняя открытка, таймер, терминал. Разведка через **F12** → HTML-комментарий в **Base64** (`TlkyMDI3e21lcnJ5X2N0Zl9nMXJsfQ==`) | `NY2027{merry_ctf_g1rl}` |
| **Уровень 2** | Telegram | Кружочек + **Вопрос 3** (порт SSH = `22`) + картинка **файлом без сжатия** (стеганография: PNG `tEXt` + хвост файла) | `NY2027{st3g0_sn0wfl4k3}` |
| **Уровень 3** | Telegram | Кружочек + **Вопрос 4** (страна новогодней ёлки = `Германия`) + «перехваченная переписка»: **Морзе из эмодзи** (`💡`/`⚫`) + **Цезарь ROT+3** | `NY2027{FROST_CRYPT2}` |
| **Уровень 4** | Сайт | Кружочек + **Вопрос 5** (`SQL-инъекция`) + учебная клиентская «Панель администратора Санты» (`' OR 1=1 --`) | `NY2027{sql1_s4nt4_byp4ss}` |
| **Уровень 5** | Сайт | Кружочек + **Вопрос 6** (`robots.txt`) + «Кабинет Санты» (`is_admin=false` / `role=guest` → правка `localStorage` или `cookie` в DevTools) | `NY2027{c00k13_m0nst3r_r00t}` |
| **Уровень 6** | Сайт + Bot | Разведка `/robots.txt` → `/secret-gift-2027/` → скрытый триггер `HEARTBEAT_2027` → **Скрытый вопрос 7** («Сколько лет мы встречаемся?») → **Вопрос 8** (триада CIA) | Триггер `HEARTBEAT_2027`, Q7 гибкий (`3`, `3 года`, `три года`...) |
| **Уровень 7** | Telegram | Финальный кружочек + запароленный `.zip`-архив (пароль `OLIVIE-22-3`) с сертификатом → мастер-код `MASTER-NY2027-LOVE` → **живой таймер до 2027** + финальный кружочек | `MASTER-NY2027-LOVE` |

---

## 📁 Структура проекта

```text
Ksu_xmas_bot/
├── README.md
├── .gitignore
├── bot/
│   ├── .env.example              # Шаблон настроек (токен, флаги, кружочки, таймер, Q7)
│   ├── requirements.txt          # Зависимости Python
│   ├── main.py                   # Точка входа бота (aiogram 3)
│   ├── config.py                 # Загрузка конфигурации из .env
│   ├── states.py                 # FSM-состояния квеста и админки
│   ├── db.py                     # Сохранение прогресса в SQLite (aiosqlite)
│   ├── quest_data.py             # Все 8 вопросов, допустимые ответы и подсказки
│   ├── content.py                # ВСЕ тексты бота, 8 вопросов, подсказки и кнопки (редактировать здесь!)
│   ├── quest_data.py             # Загрузка вопросов и логика проверки ответов
│   ├── handlers/
│   │   ├── admin.py              # /get_id и /reset
│   │   ├── common.py             # /start, /status, /hint, /site, /timer
│   │   ├── quest.py              # Прохождение всех 7 уровней
│   │   └── utils.py              # Отправка video_note, прогресс-бар, таймер
│   ├── keyboards/
│   │   └── menus.py              # Reply/Inline клавиатуры и кнопки Mini App
│   ├── scripts/
│   │   ├── embed_stego.py        # Вшивание флага в PNG/JPG картинку
│   │   └── create_final_zip.py   # Генерация запароленного финального ZIP
│   └── assets/
│       ├── santa_firewall_clue.png
│       └── gift_2027_encrypted.zip
└── web/
    ├── index.html                # Главная (Уровень 1 + Терминал + SQLi + Кабинет)
    ├── styles.css                # Тёмная неоновая новогодняя тема
    ├── app.js                    # Снег, таймер, терминал, проверки Уровней 1/4/5
    ├── robots.txt                # Подсказка пути /secret-gift-2027/
    └── secret-gift-2027/
        └── index.html            # Секретный раздел с триггером 7-го вопроса
```

---

## 🚀 1. Установка и запуск Telegram-бота

Требуется **Python 3.11+**.

```powershell
# 1. Создайте и активируйте виртуальное окружение
python -m venv .venv
.\.venv\Scripts\Activate.ps1    # Windows PowerShell
# source .venv/bin/activate     # Linux / macOS

# 2. Установите зависимости
pip install -r bot/requirements.txt

# 3. Создайте .env из шаблона и впишите BOT_TOKEN (от @BotFather)
Copy-Item bot/.env.example bot/.env

# 4. Сгенерируйте артефакты (стего-картинку и финальный ZIP)
python bot/scripts/embed_stego.py
python bot/scripts/create_final_zip.py

# 5. Запустите бота
python bot/main.py
```

---

## 🌐 2. Деплой статического сайта (`/web`)

Папка `web/` не требует сборки — это чистый `HTML/CSS/JS`:

- **GitHub Pages (рекомендуется):** в проекте уже готов workflow [`.github/workflows/deploy-pages.yml`](.github/workflows/deploy-pages.yml), который публикует только папку `web/`. В настройках репозитория откройте **Settings → Pages → Source** и выберите **GitHub Actions**, затем сделайте `git push` в `main`.
- **Vercel / Netlify:** перетащите папку `web/` в панель Netlify Drop или выберите `web` как *Root Directory* в Vercel.
- **Telegram Mini App:** пропишите HTTPS-ссылку на задеплоенный сайт в `WEB_APP_URL` внутри `bot/.env` — бот автоматически добавит кнопки открытия как **Mini App** и в обычном браузере (для удобного использования F12 на ПК).

---

## 🎥 3. Как получить `FILE_ID` видеокружочков

1. Запустите бота (`python bot/main.py`).
2. Отправьте боту команду `/get_id` (бот также покажет ваш Telegram User ID — впишите его в `ADMIN_IDS` в `bot/.env`).
3. Запишите или перешлите боту свой видеокружочек (или ответьте командой `/get_id` на уже отправленный кружочек).
4. Бот мгновенно вернёт строку `FILE_ID`.
5. Вставьте полученные `FILE_ID` в `bot/.env`:

```env
VIDEO_NOTE_INTRO=DQACAgIAAxk...
VIDEO_NOTE_LEVEL2=DQACAgIAAxk...
VIDEO_NOTE_LEVEL3=DQACAgIAAxk...
VIDEO_NOTE_LEVEL4=DQACAgIAAxk...
VIDEO_NOTE_LEVEL5=DQACAgIAAxk...
VIDEO_NOTE_LEVEL6=DQACAgIAAxk...
VIDEO_NOTE_FINAL_BOSS=DQACAgIAAxk...
VIDEO_NOTE_FINALE=DQACAgIAAxk...
```

> Если оставить какое-то поле пустым, бот просто пропустит отправку кружочка на этом шаге и не выдаст ошибку.

---

## 🖼️ 4. Как вшить флаг в свою картинку (Уровень 2)

### Способ А — готовым Python-скриптом (рекомендуется)
Скрипт вшивает флаг одновременно в **PNG-метаданные (`tEXt`)** и в **хвост бинарного файла** (работает с PNG и JPG):

```powershell
python bot/scripts/embed_stego.py --input "path/to/your_photo.png" --flag "NY2027{st3g0_sn0wfl4k3}"
```

### Способ Б — быстрая команда в одну строку (в конец файла)
- **Windows PowerShell:**
  ```powershell
  Add-Content -Path "bot/assets/santa_firewall_clue.png" -Value "`nFLAG: NY2027{st3g0_sn0wfl4k3}" -Encoding UTF8
  ```
- **Linux / macOS (Bash):**
  ```bash
  echo -e "\nFLAG: NY2027{st3g0_sn0wfl4k3}" >> bot/assets/santa_firewall_clue.png
  ```
- **Через `exiftool` (в EXIF-комментарий):**
  ```bash
  exiftool -Comment="NY2027{st3g0_sn0wfl4k3}" bot/assets/santa_firewall_clue.png
  ```

> **Важно:** бот отправляет эту картинку через `answer_document` (как файл без сжатия), чтобы Telegram не удалил метаданные и хвост файла.

---

## ✏️ 5. Как редактировать 8 вопросов, флаги и таймер

### 1) Скрытый 7-й вопрос («Сколько лет мы встречаемся?»)
Откройте `bot/.env` и укажите все допустимые варианты ответа через запятую (проверка нечувствительна к регистру, букве `ё/е` и знакам препинания):

```env
Q7_VALID_ANSWERS=3,3 года,три,три года,3г,3 г,три годика,3 годика
```

Не забудьте обновить пароль от финального ZIP-архива (`ZIP_PASSWORD=OLIVIE-22-3`) и пересоздать архив командой `python bot/scripts/create_final_zip.py`!

### 2) Все остальные вопросы (1–8) и подсказки
Откройте [bot/quest_data.py](bot/quest_data.py) — все 8 вопросов находятся в функции `build_questions(config)`:
- `prompt` — текст вопроса;
- `accepted_answers` — кортеж допустимых ответов;
- `allow_substring` — если `True`, ответ засчитывается, если содержит любую из фраз;
- `hint` — текст подсказки при нажатии кнопки **«💡 Нужна подсказка»**.
### 2) Все вопросы (1–8), подсказки, кнопки и тексты сообщений
Все тексты бота вынесены в **один файл** — [bot/content.py](bot/content.py):
- `BUTTONS` — названия кнопок;
- `QUESTIONS` — все 8 вопросов (`prompt` — текст вопроса, `answers` — список допустимых ответов, `hint` — подсказка, `success` — похвала, `allow_substring` — частичное совпадение);
- `FLAG_HINTS` — подсказки для этапов ввода флагов `NY2027{...}` и кодов;
- `STAGE_LABELS` — названия этапов в разделе «Прогресс»;
- `MESSAGES` — все остальные сообщения бота (приветствие, переходы между уровнями, перехват, финал, таймер).

Подсказки к этапам ввода флагов лежат в словаре `STATE_HINTS` в том же файле.
После правок в `bot/content.py` просто перезапусти бота (`python bot/main.py`).

### 3) Флаги и ключ доступа
Если меняете флаги в `bot/.env`:
- `SITE_ACCESS_KEY`, `FLAG_LEVEL4`, `FLAG_LEVEL5` — обновите также в объекте `QUEST_CONFIG` в начале [web/app.js](web/app.js).
- `FLAG_LEVEL1` — закодируйте новый флаг в Base64 и замените строку в HTML-комментарии в [web/index.html](web/index.html).
- `FLAG_LEVEL2` — пересоздайте картинку через `python bot/scripts/embed_stego.py`.
- `HIDDEN_Q7_TRIGGER` — обновите также в [web/secret-gift-2027/index.html](web/secret-gift-2027/index.html).

### 4) Дата и время новогоднего таймера
- **В боте (`bot/.env`):**
  ```env
  NEW_YEAR_TARGET=2027-01-01 00:00:00
  TIMEZONE_OFFSET_HOURS=3
  ```
- **На сайте (`web/app.js`):**
  ```js
  newYearTargetISO: "2027-01-01T00:00:00+03:00",
  ```

---

## 🛠️ Команды бота
- `/start` — запуск или восстановление квеста
- `/status` — текущий прогресс (`Вопросы X/8`, `Флаги Y/5`, подсказки)
- `/hint` — подсказка для текущего шага
- `/site` — ссылки на сайт квеста и Telegram Mini App
- `/timer` — живой обратный отсчёт до Нового года
- `/get_id` *(админ)* — получить `FILE_ID` видеокружочка или файла
- `/reset` *(админ)* — сбросить свой прогресс для повторного тестирования
