"""Voice reference for the character who only answers in a grouped take: their lines from the animatic, one after
another, with silent gaps between them (in the take, they listen to the other one, who is out of frame).

Usage: uv run --with numpy python voces_seguidas.py <cuadro> salida.mp3 <inicio1> <inicio2> … [--huecos 1.6,2.6] [--antes 0.5] [--cola 1.0]
  inicio: second of the line in the animatic's salida/<cuadro>/calendario.json (two decimals)
  --huecos: silence after each line except the last (a single value applies to all; default 1.6)
Prints the duration and the second at which each line starts in the reference.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
# The animatic: ANIMATICA; otherwise the published copy's (film/animatic) or the simulation's
if os.environ.get("ANIMATICA"):
    ANIMATICA = Path(os.environ["ANIMATICA"])
    if not ANIMATICA.is_dir():
        raise SystemExit(f"ANIMATICA no es una carpeta: {ANIMATICA}")
else:
    ANIMATICA = AQUI.parent / "animatic"
    if not ANIMATICA.is_dir():
        ANIMATICA = (AQUI / "../../../../ejecuciones/20261004-115906-s1929/video/animatica").resolve()
SR = 44100


def leer(ruta: Path, desde: float, dur: float | None) -> np.ndarray:
    crudo = subprocess.run(["ffmpeg", "-v", "error", "-i", str(ruta), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                           capture_output=True, check=True).stdout
    x = np.frombuffer(crudo, dtype=np.float32)[int(desde * SR):]
    return x[:int(dur * SR)] if dur else x


def opcion(args: list, nombre: str, defecto: str) -> str:
    if nombre in args:
        i = args.index(nombre)
        valor = args[i + 1]
        del args[i:i + 2]
        return valor
    return defecto


def main(args: list) -> None:
    huecos = [float(h) for h in opcion(args, "--huecos", "1.6").split(",")]
    antes, cola = float(opcion(args, "--antes", "0.5")), float(opcion(args, "--cola", "1.0"))
    cuadro, salida, inicios = args[0], args[1], [float(x) for x in args[2:]]
    cal = json.loads((ANIMATICA / "salida" / cuadro / "calendario.json").read_text(encoding="utf-8"))
    reps = {round(r["inicio"], 2): r for r in cal["replicas"]}
    trozos, t, marcas = [np.zeros(int(antes * SR), np.float32)], antes, []
    for k, i in enumerate(inicios):
        r = reps[round(i, 2)]
        v = r["voces"][0]
        x = leer(ANIMATICA / v["audio"], v.get("recorte", 0.0), v["duracion"] + 0.25 if "duracion" in v else None)
        marcas.append((round(t, 2), r["texto"][:40]))
        trozos.append(x)
        t += len(x) / SR
        h = cola if k == len(inicios) - 1 else huecos[min(k, len(huecos) - 1)]
        trozos.append(np.zeros(int(h * SR), np.float32))
        t += h
    pista = np.concatenate(trozos)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-b:a", "128k",
                    salida], input=pista.tobytes(), check=True)
    print(salida, round(len(pista) / SR, 2), "s", marcas)


if __name__ == "__main__":
    main(sys.argv[1:])
