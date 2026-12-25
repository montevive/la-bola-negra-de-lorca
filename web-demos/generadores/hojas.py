# /// script
# dependencies = ["pillow"]
# ///
"""A sheet for each character: three sheets and, for each character, two shots to choose from.

Leaves in the destination, for each character, N-hoja.webp, N-a.webp and N-b.webp, with the provenance mark; and
datos.json, with which of the two is the one to point at. The files have a number and a letter: the name of the take
would give the answer away.

The two shots of Don Pancracio are the same moment of two takes requested from the same frame, one with his sheet and
the other without it. Those of the Mother and Carlos are from the first version of their scene and from the one in the film.

Needs ffmpeg and, for the mark, node.
"""

import io
import json
import subprocess
from pathlib import Path

from PIL import Image

import procedencia

VIDEO = Path("ejecuciones/20261004-115906-s1929/video")
HOJAS = VIDEO / "referencias/personajes"
HOJA, PLANO, CALIDAD = (1376, 768), (720, 540), 84
NANO, SEEDANCE, WAN = "Nano Banana Pro", "Seedance 2.5", "Wan 2.2 Animate"
# Of each shot: the video, the second, the center of the crop and its height, as fractions of the frame, and the model that made it.
PERSONAJES = [
    {"hoja": "pancracio-hoja-b.png", "respuesta": 1, "planos": [
        ("final/II/rehacer/tomas/E-U-P43-a.mp4", 4.7, (0.60, 0.29), 0.48, SEEDANCE),
        ("final/II/rehacer/tomas/E-U-P43-b.mp4", 4.7, (0.63, 0.29), 0.48, SEEDANCE)]},
    {"hoja": "madre-hoja.png", "respuesta": 0, "planos": [
        ("final/I-3/I-3-1080-sonido.mp4", 25, (0.54, 0.30), 0.50, SEEDANCE),
        ("final/I-3-v4/I-3-v4-sonido.mp4", 31, (0.53, 0.30), 0.50, SEEDANCE)]},
    {"hoja": "carlos-hoja-a.png", "respuesta": 1, "planos": [
        ("final/I-2-v1/I-2.mp4", 42, (0.42, 0.36), 0.72, SEEDANCE),
        ("final/I-2-v3/I-2-v3-sonido.mp4", 66, (0.50, 0.45), 0.88, WAN)]},
]


def fotograma(video: Path, segundo: float) -> Image.Image:
    r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-ss", str(segundo), "-i", str(video), "-frames:v", "1", "-c:v", "png", "-f", "image2pipe", "-"],
                       capture_output=True)
    if r.returncode or not r.stdout:
        raise RuntimeError(f"ffmpeg no ha sacado el fotograma de {video.name}:\n{r.stderr.decode()[-2000:]}")
    return Image.open(io.BytesIO(r.stdout)).convert("RGB")


def recortar(imagen: Image.Image, centro: tuple[float, float], alto: float) -> Image.Image:
    """A crop with the proportions of PLANO; if it goes out of the frame, it is moved to the edge."""
    h = alto * imagen.height
    w = h * PLANO[0] / PLANO[1]
    x = min(max(centro[0] * imagen.width - w / 2, 0), imagen.width - w)
    y = min(max(centro[1] * imagen.height - h / 2, 0), imagen.height - h)
    return imagen.resize(PLANO, Image.LANCZOS, box=(x, y, x + w, y + h))


def generar(fuentes: Path, destino: Path, puertas: dict) -> None:
    marcas = {m: procedencia.xmp(procedencia.marca("hojas", m)) for m in (NANO, SEEDANCE, WAN)}
    for n, personaje in enumerate(PERSONAJES, 1):
        with Image.open(fuentes / HOJAS / personaje["hoja"]) as hoja:
            hoja.convert("RGB").resize(HOJA, Image.LANCZOS).save(destino / f"{n}-hoja.webp", "WEBP", quality=CALIDAD, method=6, xmp=marcas[NANO])
        for letra, (video, segundo, centro, alto, modelo) in zip("ab", personaje["planos"], strict=True):
            plano = recortar(fotograma(fuentes / VIDEO / video, segundo), centro, alto)
            plano.save(destino / f"{n}-{letra}.webp", "WEBP", quality=CALIDAD, method=6, xmp=marcas[modelo])
    datos = {"hoja": HOJA, "plano": PLANO, "respuestas": [p["respuesta"] for p in PERSONAJES]}
    (destino / "datos.json").write_text(json.dumps(datos, separators=(",", ":")), encoding="utf-8")
