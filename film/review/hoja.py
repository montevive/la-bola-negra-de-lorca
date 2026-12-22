"""Labeled sheet of frames for the director to review before spending on video: a 2-column grid, 960×540 per
image, with the label on a black band at the top (this Mac's ffmpeg has no drawtext).

Usage: uv run --with pillow python hoja.py salida.jpg img1.png "1 · P44 inicio" img2.png "2 · P44 fin" …
"""

import sys

from PIL import Image, ImageDraw, ImageFont

ANCHO, ALTO, COLUMNAS = 960, 540, 2


def hoja(salida: str, pares: list) -> None:
    filas = (len(pares) + COLUMNAS - 1) // COLUMNAS
    lienzo = Image.new("RGB", (ANCHO * COLUMNAS, ALTO * filas), "black")
    try:
        letra = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 30)
    except OSError:
        letra = ImageFont.load_default()
    for i, (ruta, rotulo) in enumerate(pares):
        im = Image.open(ruta).convert("RGB").resize((ANCHO, ALTO))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, ANCHO, 46], fill=(0, 0, 0))
        d.text((12, 8), rotulo, font=letra, fill=(255, 220, 0))
        lienzo.paste(im, ((i % COLUMNAS) * ANCHO, (i // COLUMNAS) * ALTO))
    lienzo.save(salida, quality=90)


if __name__ == "__main__":
    salida, *resto = sys.argv[1:]
    if not resto or len(resto) % 2:
        raise SystemExit("uso: hoja.py salida.jpg img1 rótulo1 [img2 rótulo2 …]")
    hoja(salida, list(zip(resto[::2], resto[1::2])))
