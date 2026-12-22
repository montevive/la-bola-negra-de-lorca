"""Review copy of an edited scene with the shot number, take and camera printed at the top left.

Usage: uv run --with pillow python rotular.py III-3   → III-3/III-3-rotulado.mp4 (run montar.py first)

ffmpeg is built without drawtext: each label is painted to a PNG, and they form a track overlaid once.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

from montar import AQUI, cargar, linea_de_tiempo, nombre

MARGEN = 24


def tramos(planos: list) -> list:
    return [{"n": p["n"], "desde": p["nuevo_inicio"], "hasta": round(p["nuevo_inicio"] + p["dur"], 3),
             "texto": f"P{p['n']} · {Path(p['elegida']).stem} · {p['camara']}"} for p in linea_de_tiempo(planos)
            if not p.get("fuera")]


def lista(trs: list, carpeta: Path) -> str:
    """The labels for the concat demuxer, each lasting as long as its shot (the last is repeated: the demuxer requires it)."""
    lineas = [f"file '{carpeta / f'{t["n"]:02d}.png'}'\nduration {round(t['hasta'] - t['desde'], 3)}\n" for t in trs]
    return "".join(lineas) + f"file '{carpeta / f'{trs[-1]["n"]:02d}.png'}'\n"


LIENZO = (1400, 72)   # all labels the same size (concat requires it); the rest is transparent


def _pintar(texto: str, ruta: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont
    fuente = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 44)
    caja = ImageDraw.Draw(Image.new("RGBA", (1, 1))).textbbox((0, 0), texto, font=fuente)
    img = Image.new("RGBA", LIENZO, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, min(caja[2] + 32, LIENZO[0] - 1), LIENZO[1] - 1), fill=(0, 0, 0, 160))
    d.text((16, 10), texto, font=fuente, fill=(255, 255, 255, 255))
    img.save(ruta)


def rotular(cuadro: str, raiz: Path = AQUI, solo: tuple | None = None) -> Path:
    """First the label track (PNG with transparency, 24 fps) and then a single overlay: with one PNG per input,
    ffmpeg opens one input per shot and chokes."""
    trs = tramos(cargar(raiz / cuadro / "planos.json", solo))
    base = nombre(cuadro, solo)
    montado, salida = raiz / cuadro / f"{base}.mp4", raiz / cuadro / f"{base}-rotulado.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        for t in trs:
            _pintar(t["texto"], Path(tmp) / f"{t['n']:02d}.png")
        (Path(tmp) / "lista.txt").write_text(lista(trs, Path(tmp)))
        pista = Path(tmp) / "rotulos.mov"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(Path(tmp) / "lista.txt"),
                        "-vf", "fps=24,format=rgba", "-c:v", "qtrle", str(pista)], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(montado), "-i", str(pista), "-filter_complex",
                        f"[0:v][1:v]overlay={MARGEN}:{MARGEN}:eof_action=pass[v]", "-map", "[v]", "-map", "0:a",
                        "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "copy", str(salida)], check=True)
    return salida


if __name__ == "__main__":
    if len(sys.argv) not in (2, 4):
        raise SystemExit(__doc__)
    print(rotular(sys.argv[1], solo=(int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) == 4 else None))
