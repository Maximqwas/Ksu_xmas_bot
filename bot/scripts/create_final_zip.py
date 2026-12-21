"""Скрипт создания финального запароленного ZIP-архива (Уровень 7).

Создаёт архив bot/assets/gift_2027_encrypted.zip с сертификатом агента и финальным мастер-кодом.
Пароль и мастер-код берутся из bot/.env (или передаются флагами CLI).

Запуск:
    python bot/scripts/create_final_zip.py
    python bot/scripts/create_final_zip.py --password "OLIVIE-22-3" --code "MASTER-NY2027-LOVE"
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

BOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BOT_DIR))
from answers import KEYS_AND_FLAGS  # noqa: E402

load_dotenv(BOT_DIR / ".env")
load_dotenv(BOT_DIR.parent / ".env")


def build_certificate_txt(agent_name: str, master_code: str) -> str:
    return f"""====================================================================
      OPERATION: SANTA'S FIREWALL // NEW YEAR 2027: ROOT ACCESS
                 ОФИЦИАЛЬНЫЙ СЕРТИФИКАТ АГЕНТА
====================================================================

Настоящим подтверждается, что Агент {agent_name}:
  [x] Успешно завершила обучение по кибербезопасности
  [x] Восстановила все повреждённые данные от помощника-эльфа
  [x] Остановила Крампуса (Krampus.exe) и прошла все 7 уровней защиты
  [x] Ответила на 8 из 8 вопросов (включая секретный протокол сердца!)
  [x] Спасла Новый 2027 год и все подарки

ФИНАЛЬНЫЙ МАСТЕР-КОД ДЛЯ TELEGRAM-БОТА:
>>> {master_code} <<<

Отправь этот код боту, чтобы запустить финальный обратный отсчёт
и получить последнее послание!

С наступающим Новым 2027 годом! Люблю тебя! ❤️🎄✨
====================================================================
"""


def build_certificate_html(agent_name: str, master_code: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8" />
  <title>Сертификат Агента — {agent_name}</title>
  <style>
    body {{
      margin: 0; min-height: 100vh; display: grid; place-items: center;
      background: #060913; color: #eaf4ff; font-family: "Segoe UI", system-ui, sans-serif;
    }}
    .cert {{
      max-width: 660px; padding: 36px; border-radius: 20px; text-align: center;
      background: linear-gradient(145deg, #0d1629, #09101f);
      border: 2px solid #00f5d4; box-shadow: 0 0 40px rgba(0, 245, 212, 0.2);
    }}
    h1 {{ color: #00f5d4; margin-bottom: 8px; }}
    .name {{ font-size: 1.8rem; color: #2ef296; font-weight: 800; margin: 14px 0; }}
    .code {{
      display: inline-block; margin: 18px 0; padding: 12px 22px; border-radius: 12px;
      font-family: Consolas, monospace; font-size: 1.25rem; font-weight: 700;
      color: #ffd166; border: 1px dashed #ffd166; background: rgba(0,0,0,0.4);
    }}
    p {{ color: #cfe0fa; line-height: 1.6; }}
  </style>
</head>
<body>
  <div class="cert">
    <div>🎄🔐 OPERATION: SANTA'S FIREWALL // 2027</div>
    <h1>СЕРТИФИКАТ ROOT ACCESS</h1>
    <div class="name">Агент {agent_name}</div>
    <p>
      Поздравляю с блестящим прохождением всех 7 уровней CTF-квеста
      и с окончанием обучения по кибербезопасности! 🎓✨<br />
      Подарки и Оливье спасены, доступ к 2027 году открыт!
    </p>
    <div>Финальный мастер-код для Telegram-бота:</div>
    <div class="code">{master_code}</div>
    <p>С наступающим Новым годом! Бесконечно горжусь тобой и люблю тебя ❤️</p>
  </div>
</body>
</html>
"""


def create_encrypted_zip(output_path: Path, password: str, agent_name: str, master_code: str) -> None:
    try:
        import pyzipper
    except ImportError as exc:
        raise SystemExit(
            "Для создания запароленного ZIP установите pyzipper: pip install pyzipper"
        ) from exc

    output_path.parent.mkdir(parents=True, exist_ok=True)
    cert_txt = build_certificate_txt(agent_name, master_code).encode("utf-8")
    cert_html = build_certificate_html(agent_name, master_code).encode("utf-8")

    with pyzipper.AESZipFile(
        output_path,
        "w",
        compression=pyzipper.ZIP_DEFLATED,
        encryption=pyzipper.WZ_AES,
    ) as zf:
        zf.setpassword(password.encode("utf-8"))
        zf.writestr("CERTIFICATE_2027.txt", cert_txt)
        zf.writestr("certificate_2027.html", cert_html)

    print(f"[OK] Запароленный ZIP-архив создан: {output_path}")
    print(f"[OK] Пароль от архива: {password}")
    print(f"[OK] Мастер-код внутри: {master_code}")


def main() -> None:
    default_pass = KEYS_AND_FLAGS["zip_password"].strip()
    default_code = KEYS_AND_FLAGS["final_master_code"].strip()
    default_name = os.getenv("AGENT_NAME", "Ксюша").strip()
    default_out = BOT_DIR / "assets" / "gift_2027_encrypted.zip"

    parser = argparse.ArgumentParser(description="Создание финального запароленного ZIP для Уровня 7")
    parser.add_argument("--output", type=Path, default=default_out, help="Путь к выходному ZIP")
    parser.add_argument("--password", type=str, default=default_pass, help="Пароль архива")
    parser.add_argument("--name", type=str, default=default_name, help="Имя агента")
    parser.add_argument("--code", type=str, default=default_code, help="Финальный мастер-код")
    args = parser.parse_args()

    create_encrypted_zip(args.output, args.password, args.name, args.code)


if __name__ == "__main__":
    main()
