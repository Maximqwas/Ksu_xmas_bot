"""Скрипт создания стеганографической картинки для Уровня 2.

Вшивает флаг формата NY2027{...} одновременно:
1) в PNG-метаданные (tEXt-чанки Comment / Author / SecretFlag) — видно в exiftool / strings;
2) в хвост файла после PNG IEND — видно в Блокноте, hex-редакторе, strings и tail.

Запуск:
    python bot/scripts/embed_stego.py
    python bot/scripts/embed_stego.py --input my_photo.png --flag "NY2027{custom_flag}"
"""

from __future__ import annotations

import argparse
import os
import struct
import sys
import zlib
from pathlib import Path

from dotenv import load_dotenv

BOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BOT_DIR))
from answers import KEYS_AND_FLAGS  # noqa: E402

load_dotenv(BOT_DIR / ".env")
load_dotenv(BOT_DIR.parent / ".env")


def _create_default_cyber_card(output_path: Path) -> None:
    """Создаёт праздничную кибер-открытку (через Pillow или встроенный PNG-генератор)."""
    try:
        from PIL import Image, ImageDraw, ImageFont

        w, h = 960, 540
        img = Image.new("RGB", (w, h), (7, 12, 26))
        draw = ImageDraw.Draw(img)

        # Рамка и неоновые линии
        draw.rectangle([20, 20, w - 20, h - 20], outline=(0, 245, 212), width=3)
        draw.rectangle([34, 34, w - 34, h - 34], outline=(46, 242, 150), width=1)

        # Снежинки-точки
        for i in range(0, w, 48):
            y = (i * 37) % (h - 80) + 40
            draw.ellipse([i, y, i + 4, y + 4], fill=(180, 235, 255))

        font_lg = ImageFont.load_default()
        draw.text((70, 90), "OPERATION: SANTA'S FIREWALL // 2027", fill=(0, 245, 212), font=font_lg)
        draw.text((70, 150), "LEVEL 2 ARTIFACT :: INTERCEPTED GREETING CARD", fill=(255, 209, 102), font=font_lg)
        draw.text(
            (70, 230),
            "Look deeper than pixels, Agent.\nCheck metadata (EXIF / PNG tEXt) or the tail of this file!",
            fill=(234, 244, 255),
            font=font_lg,
        )
        draw.text((70, 390), "STATUS: ENCRYPTED BY GRINCH_0x26", fill=(255, 59, 107), font=font_lg)
        draw.text((70, 440), "TIP: strings santa_firewall_clue.png | grep NY2027", fill=(142, 164, 200), font=font_lg)

        img.save(output_path, format="PNG")
    except ImportError:
        # Минимальный валидный 128x128 PNG без внешних зависимостей
        w, h = 128, 128
        raw = b"".join(b"\x00" + bytes([7, 18, 38]) * w for _ in range(h))

        def chunk(tag: bytes, data: bytes) -> bytes:
            crc = zlib.crc32(tag + data) & 0xFFFFFFFF
            return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

        ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
        png = (
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw))
            + chunk(b"IEND", b"")
        )
        output_path.write_bytes(png)


def _inject_png_text_chunk(png_bytes: bytes, key: str, value: str) -> bytes:
    """Вставляет tEXt-чанк перед IEND (если файл является PNG)."""
    if not png_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return png_bytes
    iend_marker = b"\x00\x00\x00\x00IEND\xaeB`\x82"
    idx = png_bytes.rfind(iend_marker)
    if idx == -1:
        return png_bytes

    payload = key.encode("latin-1") + b"\x00" + value.encode("utf-8")
    crc = zlib.crc32(b"tEXt" + payload) & 0xFFFFFFFF
    text_chunk = struct.pack(">I", len(payload)) + b"tEXt" + payload + struct.pack(">I", crc)
    return png_bytes[:idx] + text_chunk + png_bytes[idx:]


def embed_flag(input_path: Path | None, output_path: Path, flag: str) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if input_path and input_path.exists():
        raw = input_path.read_bytes()
    else:
        _create_default_cyber_card(output_path)
        raw = output_path.read_bytes()

    # 1. Вшиваем в PNG tEXt-метаданные (если PNG)
    raw = _inject_png_text_chunk(raw, "Comment", f"Santa Firewall Secret Flag: {flag}")
    raw = _inject_png_text_chunk(raw, "Author", "Grinch_0x26")

    # 2. Дописываем читаемый хвост после конца файла (работает для PNG и JPG)
    trailer = (
        f"\n\n=== SANTA_FIREWALL_STEGO_TRAILER ===\n"
        f"FLAG: {flag}\n"
        f"MESSAGE: Great job, Agent! Send this flag to the Telegram bot.\n"
        f"====================================\n"
    ).encode("utf-8")

    output_path.write_bytes(raw + trailer)
    print(f"[OK] Стего-картинка создана: {output_path}")
    print(f"[OK] Вшитый флаг: {flag}")


def main() -> None:
    default_flag = KEYS_AND_FLAGS["flag_level2"].strip()
    default_out = BOT_DIR / "assets" / "santa_firewall_clue.png"

    parser = argparse.ArgumentParser(description="Вшивание флага в картинку для Уровня 2")
    parser.add_argument("--input", type=Path, default=None, help="Путь к вашей исходной картинке (PNG/JPG)")
    parser.add_argument("--output", type=Path, default=default_out, help="Куда сохранить результат")
    parser.add_argument("--flag", type=str, default=default_flag, help="Флаг формата NY2027{...}")
    args = parser.parse_args()

    embed_flag(args.input, args.output, args.flag)


if __name__ == "__main__":
    main()
