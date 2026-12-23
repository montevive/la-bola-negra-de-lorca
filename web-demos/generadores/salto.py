# /// script
# dependencies = ["numpy", "opencv-python-headless", "pillow"]
# ///
"""Find the jump: four takes of the film as sheets of frames, and what the detector measures in the original
videos.

Leaves in the destination, for each take, its sheets (<take>-0.webp, <take>-1.webp…: 24 frames of 480×270 each)
and its thumbnail (<take>.webp), all with the provenance mark; and datos.json, with the sizes the page needs to
cut the sheets up and the result of the detector on the original video, before it was compressed again.

Needs ffmpeg and, for the mark, node.
"""

import io
import json
import subprocess
from bisect import bisect_right
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

import procedencia

FINAL = Path("ejecuciones/20261004-115906-s1929/video/final")
# In the order of the page: its name, the video and how many frames are shown (None, all).
TOMAS = [
    ("sienta", "I-2/rehacer/tomas/S17-general-P50-v1.mp4", None),
    ("madre", "I-3/rehacer/tomas/A5-madre-P08-P10-v1.mp4", None),
    ("habla", "I-2/rehacer/tomas/S1-padre-P09-P13-v1.mp4", 120),    # it runs 15 s: the whole take does not fit in TOPE
    ("levanta", "I-2/rehacer/tomas/S12-general-P23-v1.mp4", None),
]
FPS, ANCHO, ALTO = 24, 480, 270
COLUMNAS, FILAS = 6, 4
PASO = 272                       # from one row to the next: a multiple of 16, the WebP block. At 270, each row is
                                 # compressed differently and an extra difference shows up every 6 frames
TOPE = 1_500_000                 # bytes of all the sheets of a take, with their mark
CALIDADES = range(20, 91)        # from worst to best; it keeps the best one that fits
FACTOR, SUELO = 4, 2.5           # those of the detector: saltos.mjs
CINE = f"crop=846:476:4:0,scale={ANCHO}:{ALTO}:flags=area"    # without the bottom 4 px, and as many at the sides


def medir(video: Path, cuantos: int | None) -> dict:
    """The detector every take goes through: gray, 320×180 and mean difference from the frame before."""
    lector, anterior, difs = cv2.VideoCapture(str(video)), None, []
    if lector.get(cv2.CAP_PROP_FPS) != FPS:
        raise ValueError(f"{video.name} no va a {FPS} fotogramas por segundo")
    while cuantos is None or len(difs) < cuantos - 1:
        hay, fotograma = lector.read()
        if not hay:
            break
        gris = cv2.resize(cv2.cvtColor(fotograma, cv2.COLOR_BGR2GRAY), (320, 180)).astype(float)
        if anterior is not None:
            difs.append(np.abs(gris - anterior).mean())
        anterior = gris
    mediana = float(np.median(difs))
    umbral = max(FACTOR * mediana, SUELO)
    difs = [round(float(d), 2) for d in difs]
    i = int(np.argmax(difs)) + 1
    return {
        "mediana": round(mediana, 2),
        "maximo": {"i": i, "valor": difs[i - 1]},    # `i`: the frame that arrives, counting from 0
        "picos": [{"i": i, "valor": d} for i, d in enumerate(difs, 1) if d > umbral],
        "difs": difs,                                # for the chart, if the browser does not let the page measure
    }


def leer_fotogramas(video: Path, cuantos: int | None) -> np.ndarray:
    limite = ["-frames:v", str(cuantos)] if cuantos else []
    r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(video), *limite, "-vf", CINE, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, ALTO, ANCHO, 3)


def en_hojas(fotogramas: np.ndarray) -> list[Image.Image]:
    """From left to right and from top to bottom. The last sheet has only the rows it needs."""
    hojas, caben = [], COLUMNAS * FILAS
    for desde in range(0, len(fotogramas), caben):
        grupo = fotogramas[desde:desde + caben]
        filas = -(-len(grupo) // COLUMNAS)
        hoja = np.zeros((filas * PASO, COLUMNAS * ANCHO, 3), np.uint8)
        for k, fotograma in enumerate(grupo):
            y, x = k // COLUMNAS * PASO, k % COLUMNAS * ANCHO
            hoja[y:y + PASO, x:x + ANCHO] = np.pad(fotograma, ((0, PASO - ALTO), (0, 0), (0, 0)), "edge")
        hojas.append(Image.fromarray(hoja))
    return hojas


def a_webp(imagen: Image.Image, calidad: int, xmp: bytes) -> bytes:
    salida = io.BytesIO()
    imagen.save(salida, "WEBP", quality=calidad, method=6, xmp=xmp)
    return salida.getvalue()


def comprimir(hojas: list[Image.Image], xmp: bytes) -> tuple[int, list[bytes]]:
    """All the sheets at the same quality, the highest that fits: a change of quality between two would look like a
    jump."""
    def con(calidad: int) -> list[bytes]:
        with ThreadPoolExecutor() as hilos:
            return list(hilos.map(lambda h: a_webp(h, calidad, xmp), hojas))
    def pesa(calidad: int) -> int:
        return sum(map(len, con(calidad)))
    mejor = CALIDADES[max(0, bisect_right(CALIDADES, TOPE, key=pesa) - 1)]    # more quality, more weight
    bytes_ = con(mejor)
    if sum(map(len, bytes_)) > TOPE:
        raise ValueError(f"no cabe en {TOPE} bytes ni con calidad {mejor}")
    return mejor, bytes_


def generar(fuentes: Path, destino: Path, puertas: dict) -> None:
    tomas, xmp = [], procedencia.xmp(procedencia.marca("salto"))
    for nombre, ruta, cuantos in TOMAS:
        video = fuentes / FINAL / ruta
        fotogramas = leer_fotogramas(video, cuantos)
        calidad, hojas = comprimir(en_hojas(fotogramas), xmp)
        for k, hoja in enumerate(hojas):
            (destino / f"{nombre}-{k}.webp").write_bytes(hoja)
        (destino / f"{nombre}.webp").write_bytes(a_webp(Image.fromarray(fotogramas[0]).resize((240, 135), Image.LANCZOS), 75, xmp))
        original = medir(video, cuantos)
        peso = sum(map(len, hojas))
        tomas.append({"id": nombre, "fotogramas": len(fotogramas), "hojas": len(hojas), "mb": round(peso / 1e6, 1), "original": original})
        print(f"salto: {nombre}, {len(fotogramas)} fotogramas en {len(hojas)} hojas, calidad {calidad}, {peso / 1e6:.2f} MB; "
              f"original: mediana {original['mediana']}, picos {[(round(p['i'] / FPS, 2), p['valor']) for p in original['picos']]}")
    datos = {"fps": FPS, "ancho": ANCHO, "alto": ALTO, "paso": PASO, "columnas": COLUMNAS, "filas": FILAS, "tomas": tomas}
    (destino / "datos.json").write_text(json.dumps(datos, separators=(",", ":")), encoding="utf-8")
