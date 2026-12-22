"""Renders a scene shot by shot, in the background, without redoing the shots that have not changed.

Each shot is saved as <carpeta>/<huella>/plano.mp4, where the hash (huella) summarizes what is seen in it: camera,
duration, starting state, actions (with times relative to the shot), characters, light, code version and set. Moving a
shot in time does not change its hash; changing what happens in it does. The PNG frames exist only while rendering:
kept, the whole play would take up about 14 GB; as near-lossless video, a few hundred MB.
"""

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from calendario import FPS, estado_en

BLENDER = os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")   # on the GPU machine, ~/apps/blender/blender
AQUI = Path(__file__).resolve().parent
CODIGO = ["movimiento.py", "poses.py", "maniqui.py", "personas.py", "construir.py", "claves.py", "telas_escena.py"]
ANTES = 0.6        # seconds before the shot whose actions are still visible (head turns, gestures that are ending)
CLIP = "plano.mp4"


def version_codigo() -> str:
    h = hashlib.sha256()
    for nombre in CODIGO:
        h.update((AQUI / nombre).read_bytes())
    return h.hexdigest()[:12]


def huella_plano(cal: dict, plano: dict, extra: str) -> str:
    i, f = plano["inicio"], plano["fin"]

    def relativo(e: dict) -> dict:
        return {**{k: v for k, v in e.items() if k != "linea"}, "inicio": round(e["inicio"] - i, 4), "fin": round(e["fin"] - i, 4)}

    contenido = {
        "camara": plano["camara"], "duracion": round(f - i, 4), "luz": cal["luz"], "estado": estado_en(cal, i),
        "acciones": [relativo(a) for a in cal["acciones"] if a["inicio"] < f and a["fin"] > i - ANTES],
        "personajes": {n: {k: v for k, v in d.items() if k != "inicial"} for n, d in cal["personajes"].items()},
        "extra": extra,
    }
    return hashlib.sha256(json.dumps(contenido, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def renderizar(cal: dict, blend: Path, carpeta: Path, extra: str, blender: str = BLENDER) -> list:
    carpeta.mkdir(parents=True, exist_ok=True)
    salidas = []
    for plano in cal["planos"]:
        destino = carpeta / huella_plano(cal, plano, extra)
        n = round((plano["fin"] - plano["inicio"]) * FPS)
        if not (destino / CLIP).exists():
            shutil.rmtree(destino, ignore_errors=True)
            destino.mkdir()
            f0 = round(plano["inicio"] * FPS) + 1
            with tempfile.TemporaryDirectory() as tmp:
                subprocess.run([blender, "-b", str(blend), "-o", f"{tmp}/#####", "-F", "PNG",
                                "-s", str(f0), "-e", str(f0 + n - 1), "-a"], check=True, capture_output=True)
                provisional = destino / f"{CLIP}.tmp.mp4"
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-start_number", str(f0),
                                "-i", f"{tmp}/%05d.png", "-c:v", "libx264", "-crf", "12", "-preset", "veryfast",
                                "-pix_fmt", "yuv420p", str(provisional)], check=True)
                provisional.rename(destino / CLIP)          # the clip is kept only if the render and encoding finish
            print(f"P{plano['n']}: {n} fotogramas renderizados")
        salidas.append(destino)
    for vieja in carpeta.iterdir():
        if vieja.is_dir() and vieja not in salidas:
            shutil.rmtree(vieja)
    return salidas
