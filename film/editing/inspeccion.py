"""Inspection sheet of an edited fragment: first, middle and last frame of each shot (0.15 s in from the
cuts, so as not to land on the neighboring shot), labeled, to check continuity across cuts (objects, hands,
eyelines) before signing off the fragment.

Usage: uv run --with pillow python inspeccion.py I-2 1 8   → I-2/I-2-P01-P08-inspeccion.jpg (run montar.py first)
"""

import re
import subprocess
import sys
from pathlib import Path

from montar import AQUI, cargar, linea_de_tiempo, nombre

ANCHO, ALTO = 640, 360


def cortes(video: Path) -> list:
    """Seconds of the actual cuts in the edit. Each segment has its AAC audio rounded up (up to ~21 ms longer than
    the picture), so the cuts drift later than the timeline: about 0.3 s over 20 shots."""
    salida = subprocess.run(["ffmpeg", "-i", str(video), "-vf", "select='gt(scene,0.2)',showinfo", "-an", "-f", "null", "-"],
                            capture_output=True, text=True).stderr
    return [float(m) for m in re.findall(r"pts_time:([0-9.]+)", salida)]


def instantes(planos: list, reales: list = ()) -> list:
    """(n, camera, [start+0.15, middle, end−0.15]) of each shot in the edit, with start and end moved to the
    nearest actual cut (less than 0.6 s away) if the detected cuts are given."""
    def ajustar(t: float) -> float:
        cerca = [c for c in reales if abs(c - t) < 0.6]
        return min(cerca, key=lambda c: abs(c - t)) if cerca else t
    filas = []
    for p in (p for p in planos if not p.get("fuera")):
        a, b = ajustar(p["nuevo_inicio"]), ajustar(p["nuevo_inicio"] + p["dur"])
        filas.append((p["n"], p["camara"], [round(a + 0.15, 2), round((a + b) / 2, 2), round(b - 0.15, 2)]))
    return filas


def inspeccion(cuadro: str, solo: tuple, raiz: Path = AQUI) -> Path:
    from PIL import Image, ImageDraw, ImageFont
    base = nombre(cuadro, solo)
    video = raiz / cuadro / f"{base}.mp4"
    filas = instantes(linea_de_tiempo(cargar(raiz / cuadro / "planos.json", solo)), cortes(video))
    hoja = Image.new("RGB", (ANCHO * 3, ALTO * len(filas)), "black")
    fuente = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 22)
    for i, (n, camara, ts) in enumerate(filas):
        for j, t in enumerate(ts):
            crudo = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(video), "-frames:v", "1",
                                    "-vf", f"scale={ANCHO}:{ALTO}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                   capture_output=True, check=True).stdout
            im = Image.frombytes("RGB", (ANCHO, ALTO), crudo)
            d = ImageDraw.Draw(im)
            texto = f"P{n} {camara} · {('inicio', 'medio', 'fin')[j]}"
            d.rectangle((0, 0, d.textlength(texto, font=fuente) + 12, 30), fill=(0, 0, 0))
            d.text((6, 3), texto, font=fuente, fill="white")
            hoja.paste(im, (j * ANCHO, i * ALTO))
    salida = raiz / cuadro / f"{base}-inspeccion.jpg"
    hoja.save(salida, quality=88)
    return salida


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    print(inspeccion(sys.argv[1], (int(sys.argv[2]), int(sys.argv[3]))))
