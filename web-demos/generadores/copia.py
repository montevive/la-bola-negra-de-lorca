# /// script
# dependencies = ["numpy", "opencv-python-headless", "pillow"]
# ///
"""A copy of a copy: a frame that goes through the AI five times in a row, and what happens to a patch of wall.

Leaves in the destination the six pictures of the chain, at 1920×1080 (0.webp, the unedited set, to 5.webp),
with the provenance mark; and datos.json, with the stains and the grain of each one, measured in the original
PNG files, and the stains of the two frames that were made again.
"""

import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

import procedencia

FOTOGRAMAS = Path("ejecuciones/20261004-115906-s1929/video/final/I-3/rehacer/fotogramas")
# The second one is a scene the model composed with the first one, the clean set, as a reference for the room;
# from the third on, each one comes from editing the one before (from the job log and the prompts of the scene).
CADENA = ["vacio-general-b", "gA-ini-a", "g17-ini-a", "g17-ini-b", "g17-fin-c", "g17-fin-e"]
REHECHOS = ["g17-ini-d", "g17-fin-g"]
ORIGINAL = (2688, 1520)
ZONA = (1130, 60, 260, 130)      # the patch of wall, in the original: x, y, width, height
MANCHAS, GRANO = 4, 2            # sigmas, in px of the original
ANCHO, ALTO = 1920, 1080         # what is shown; scaling down gives 1086 rows, and the bottom 6 are left out
CALIDAD = 90


def abrir(ruta: Path) -> Image.Image:
    imagen = Image.open(ruta).convert("RGB")
    if imagen.size != ORIGINAL:
        raise ValueError(f"{ruta.name} mide {imagen.size}, no {ORIGINAL}")
    return imagen


def medir(imagen: Image.Image) -> dict[str, float]:
    """How much the brightness varies (L in Lab, from 0 to 255) in the patch of wall, without the light that falls off
    from side to side: as stains, what is left after a blur, and as grain, what a blur removes."""
    x, y, ancho, alto = ZONA
    claridad = cv2.cvtColor(np.asarray(imagen), cv2.COLOR_RGB2LAB)[y:y + alto, x:x + ancho, 0].astype(float)
    filas, columnas = np.mgrid[:alto, :ancho]
    plano = np.c_[columnas.ravel(), filas.ravel(), np.ones(claridad.size)]
    luz = plano @ np.linalg.lstsq(plano, claridad.ravel(), rcond=None)[0]
    pared = claridad - luz.reshape(claridad.shape)
    return {"manchas": round(float(cv2.GaussianBlur(pared, (0, 0), MANCHAS).std()), 1),
            "grano": round(float((pared - cv2.GaussianBlur(pared, (0, 0), GRANO)).std()), 1)}


def generar(fuentes: Path, destino: Path, puertas: dict) -> None:
    xmp, escala, medidas = procedencia.xmp(procedencia.marca("copia")), ANCHO / ORIGINAL[0], []
    for paso, nombre in enumerate(CADENA):
        imagen = abrir(fuentes / FOTOGRAMAS / f"{nombre}.png")
        medidas.append(medir(imagen))
        reducida = imagen.resize((ANCHO, round(ORIGINAL[1] * escala)), Image.LANCZOS).crop((0, 0, ANCHO, ALTO))
        reducida.save(destino / f"{paso}.webp", "WEBP", quality=CALIDAD, method=6, xmp=xmp)
        print(f"copia: paso {paso}, {medidas[-1]}")
    rehechos = [medir(abrir(fuentes / FOTOGRAMAS / f"{nombre}.png"))["manchas"] for nombre in REHECHOS]
    print(f"copia: manchas de los rehechos, {rehechos}")
    datos = {
        "nota": "Manchas y grano, medidos en los PNG originales. Las imágenes que se enseñan van reducidas: ahí el grano es menor.",
        "medido": {"imagen": ORIGINAL, "zona": ZONA},
        "zona": [round(v * escala) for v in ZONA],
        "pasos": medidas,
        "rehechos": rehechos,
    }
    (destino / "datos.json").write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
