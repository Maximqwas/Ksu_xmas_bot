"""Генератор картинки со скрытым слоем (визуальная и LSB-стеганография).

Поддерживает 3 режима работы:
  1) --mode lsb (рекомендуется для СВОЕЙ фотографии):
     Вшивает секретный код/слово в младший бит красного канала (Red Plane 0)
     поверх любой вашей фотографии. Глазом фото не меняется вообще (±1 из 255),
     но при открытии в StegOnline / Aperisolve / StegSolve (Red Plane 0) текст
     проявляется идеально чётко! Всегда сохраняется в PNG без потерь.

  2) --mode polaroid (для СВОЕЙ фотографии — вскрывается даже с телефона):
     Добавляет к фото стильную тёмную нижнюю рамку и прячет текст в ней с
     разницей +5 RGB. Проявляется при выкручивании яркости/теней/контраста
     или заливке в Paint.

  3) --mode dark (без исходного фото):
     Генерирует тёмную кибер-открытку со скрытым текстом (+5 RGB).

Примеры запуска:
    # 1. Наложить невидимый CTF-слой (Red Plane 0) на своё фото:
    python bot/scripts/create_hidden_layer.py --input "photo.jpg" --text "78542" --mode lsb

    # 2. То же самое + сохранить проверочную картинку Red Plane 0, чтобы увидеть глазами:
    python bot/scripts/create_hidden_layer.py --input "photo.jpg" --text "78542" --mode lsb --preview

    # 3. Скрытый слой в тёмной «полароид»-рамке под вашим фото:
    python bot/scripts/create_hidden_layer.py --input "photo.jpg" --text "78542" --mode polaroid

    # 4. Сгенерировать тёмную кибер-открытку без исходного фото:
    python bot/scripts/create_hidden_layer.py --text "78542" --mode dark
"""

from __future__ import annotations

import argparse
from pathlib import Path

BOT_DIR = Path(__file__).resolve().parent.parent


def _load_font(size: int):
    from PIL import ImageFont

    candidates = (
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "arial.ttf",
        "DejaVuSans-Bold.ttf",
        "LiberationSans-Bold.ttf",
        "consola.ttf",
    )
    for font_path in candidates:
        try:
            return ImageFont.truetype(font_path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _fit_font(draw, text: str, max_width: int, max_height: int):
    """Подбирает максимально крупный размер шрифта, чтобы текст красиво влез в область."""
    size = max(24, min(max_height, 180))
    while size > 18:
        font = _load_font(size)
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        if tw <= max_width and th <= max_height:
            return font, bbox
        size -= 6
    font = _load_font(18)
    return font, draw.textbbox((0, 0), text, font=font)


def create_lsb_on_photo(
    input_path: Path,
    output_path: Path,
    text: str,
    save_preview: bool = False,
) -> None:
    """Вшивает текст в Red Bit Plane 0 поверх любой фотографии."""
    from PIL import Image, ImageDraw

    if not input_path.exists():
        raise SystemExit(f"Исходное фото не найдено: {input_path}")

    img = Image.open(input_path).convert("RGB")
    w, h = img.size

    # Рисуем бинарную маску (чёрный фон = 0, белый текст = 1)
    mask = Image.new("L", (w, h), 0)
    mask_draw = ImageDraw.Draw(mask)
    font, bbox = _fit_font(mask_draw, text, int(w * 0.82), int(h * 0.35))
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x = (w - tw) // 2 - bbox[0]
    y = (h - th) // 2 - bbox[1]
    mask_draw.text((x, y), text, fill=255, font=font)

    # Записываем маску в младший бит красного канала (bit 0)
    r, g, b = img.split()
    r_data = bytearray(r.tobytes())
    m_data = mask.tobytes()

    for i in range(len(r_data)):
        bit = 1 if m_data[i] > 127 else 0
        r_data[i] = (r_data[i] & 0xFE) | bit

    new_r = Image.frombytes("L", (w, h), bytes(r_data))
    result = Image.merge("RGB", (new_r, g, b))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    # Обязательно сохраняем в PNG, чтобы сжатие JPG не уничтожило младший бит!
    if output_path.suffix.lower() != ".png":
        output_path = output_path.with_suffix(".png")
    result.save(output_path, format="PNG")

    print(f"[OK] Фото со скрытым LSB-слоем (Red Plane 0) сохранено: {output_path}")
    print(f"[OK] Скрытый текст: {text}")
    print("[TIP] Проверить можно на https://stegonline.georgeom.net/image (Browse Bit Planes -> Red 0)")

    if save_preview:
        preview_path = output_path.with_name(output_path.stem + "_RED0_PREVIEW.png")
        preview_bytes = bytes(255 if (v & 1) else 0 for v in r_data)
        Image.frombytes("L", (w, h), preview_bytes).save(preview_path, format="PNG")
        print(f"[OK] Превью слоя Red Plane 0 сохранено: {preview_path} (не отправляй этот файл девушке!)")


def create_polaroid_hidden_layer(
    input_path: Path,
    output_path: Path,
    text: str,
    delta: int = 5,
) -> None:
    """Добавляет к фото тёмную нижнюю рамку и прячет текст в ней разницей +delta RGB."""
    from PIL import Image, ImageDraw

    if not input_path.exists():
        raise SystemExit(f"Исходное фото не найдено: {input_path}")

    photo = Image.open(input_path).convert("RGB")
    pw, ph = photo.size

    pad_side = max(24, int(pw * 0.04))
    pad_top = pad_side
    pad_bottom = max(140, int(ph * 0.22))

    bg_color = (10, 14, 24)
    hidden_color = (bg_color[0] + delta, bg_color[1] + delta, bg_color[2] + delta)

    canvas = Image.new("RGB", (pw + pad_side * 2, ph + pad_top + pad_bottom), bg_color)
    canvas.paste(photo, (pad_side, pad_top))

    draw = ImageDraw.Draw(canvas)
    font, bbox = _fit_font(draw, text, int(pw * 0.85), int(pad_bottom * 0.65))
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x = (canvas.width - tw) // 2 - bbox[0]
    y = pad_top + ph + (pad_bottom - th) // 2 - bbox[1]
    draw.text((x, y), text, fill=hidden_color, font=font)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.suffix.lower() != ".png":
        output_path = output_path.with_suffix(".png")
    canvas.save(output_path, format="PNG")

    print(f"[OK] Фото в тёмной рамке со скрытым слоем сохранено: {output_path}")
    print(f"[OK] Скрытый текст в нижней рамке: {text} (RGB-разница: +{delta})")


def create_dark_card(output_path: Path, text: str, delta: int = 5) -> None:
    """Генерирует самостоятельную тёмную кибер-открытку со скрытым текстом."""
    from PIL import Image, ImageDraw, ImageFont

    output_path.parent.mkdir(parents=True, exist_ok=True)
    w, h = 900, 480
    bg_color = (10, 14, 24)
    hidden_color = (bg_color[0] + delta, bg_color[1] + delta, bg_color[2] + delta)

    img = Image.new("RGB", (w, h), bg_color)
    draw = ImageDraw.Draw(img)

    draw.rectangle([24, 24, w - 24, h - 24], outline=(24, 38, 62), width=2)
    small_font = ImageFont.load_default()
    draw.text((44, 42), "SANTA_FIREWALL // VISUAL LAYER CHECK", fill=(36, 58, 92), font=small_font)
    draw.text((44, h - 56), "Nothing to see here... or is there?", fill=(30, 48, 78), font=small_font)

    big_font, bbox = _fit_font(draw, text, int(w * 0.8), int(h * 0.45))
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x = (w - tw) // 2 - bbox[0]
    y = (h - th) // 2 - bbox[1]
    draw.text((x, y), text, fill=hidden_color, font=big_font)

    img.save(output_path, format="PNG")
    print(f"[OK] Тёмная карточка со скрытым слоем создана: {output_path}")
    print(f"[OK] Скрытый текст: {text} (RGB-разница: +{delta})")


def main() -> None:
    try:
        import PIL  # noqa: F401
    except ImportError as exc:
        raise SystemExit("Установите Pillow: pip install Pillow") from exc

    default_out = BOT_DIR / "assets" / "hidden_layer_clue.png"
    parser = argparse.ArgumentParser(description="Генератор PNG со скрытым слоем (LSB / Polaroid / Dark)")
    parser.add_argument("--input", type=Path, default=None, help="Путь к вашей фотографии (JPG/PNG)")
    parser.add_argument("--output", type=Path, default=default_out, help="Куда сохранить PNG")
    parser.add_argument("--text", type=str, default="78542", help="Секретный код или слово")
    parser.add_argument(
        "--mode",
        choices=("lsb", "polaroid", "dark"),
        default=None,
        help="Режим: lsb (невидимый слой Red Plane 0 на фото), polaroid (тёмная рамка под фото), dark (тёмная карточка)",
    )
    parser.add_argument("--delta", type=int, default=5, help="Разница RGB для режимов polaroid/dark (3..8)")
    parser.add_argument(
        "--preview",
        action="store_true",
        help="Для режима lsb: сохранить рядом картинку _RED0_PREVIEW.png для самопроверки",
    )
    args = parser.parse_args()

    mode = args.mode or ("lsb" if args.input else "dark")

    if mode == "lsb":
        if not args.input:
            raise SystemExit("Для режима --mode lsb укажите исходное фото через --input path/to/photo.jpg")
        create_lsb_on_photo(args.input, args.output, args.text, save_preview=args.preview)
    elif mode == "polaroid":
        if not args.input:
            raise SystemExit("Для режима --mode polaroid укажите исходное фото через --input path/to/photo.jpg")
        create_polaroid_hidden_layer(args.input, args.output, args.text, delta=args.delta)
    else:
        create_dark_card(args.output, args.text, delta=args.delta)


if __name__ == "__main__":
    main()
