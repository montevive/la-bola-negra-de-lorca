# /// script
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""Subtract the two pictures: four frames from a take of act II and the areas that change between them.

Leaves in the destination the four pictures, at 1280×720 and with the provenance mark, and datos.json: for each
pair, the areas that show up at each threshold of the control, computed here with those same pictures, already
compressed. The page computes them again; these tell whether the browser has read the pictures well, and are
shown if it has not.

It is the algorithm of restar.py, the script we used to compare the frames. There the pictures were 1920 px wide
with a blur of radius 3; here they are 1280, and the radius that matches is 2.

Needs node, for the mark.
"""

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

import procedencia

FOTOGRAMAS = Path("ejecuciones/20261004-115906-s1929/video/final/II/rehacer/fotogramas")
IMAGENES = {"principio": "E-urna-base-d3.png", "principio-nuevo": "E-urna-base-e2.png", "final": "E-urna-panc-g1.png", "final-retocado": "E-urna-panc-h1.png"}
# In the order of the page: its name, the two pictures and the areas restar.py found with the originals and a
# threshold of 40.
PARES = [("primero", "principio", "final", 54), ("rehecho", "principio-nuevo", "final", 10), ("retoque", "final", "final-retocado", 0)]
ANCHO, ALTO, CALIDAD, RADIO = 1280, 720, 90, 2
CORTE = (0, 0, 2688, 1512)       # of 2688×1520: without the bottom 8 rows it is 16:9
UMBRALES = range(5, 81, 5)       # those of the control on the page
MINIMO = 0.0003                  # part of the picture that an area has to exceed to count

# What the retouch removed: a lump of dark leather on dark wood. With the usual threshold (HABITUAL) it does not
# show up; with UMBRAL, it is the only thing that does. BULTO, the lump, is in pixels of a 1920-wide picture, as
# restar.py gave it.
HABITUAL, UMBRAL = 40, 20
BULTO, HOLGURA = (1444, 488, 1492, 525), 6


def preparar(origen: Path, destino: Path, xmp: bytes) -> Image.Image:
    """Saves the picture for the web and returns it as it ends up, already compressed."""
    with Image.open(origen) as original:
        if original.size != (2688, 1520):
            raise ValueError(f"{origen.name} mide {original.size}, y el corte está hecho para 2688×1520")
        original.convert("RGB").crop(CORTE).resize((ANCHO, ALTO), Image.LANCZOS).save(destino, "WEBP", quality=CALIDAD, method=6, xmp=xmp)
    with Image.open(destino) as guardada:
        return guardada.convert("RGB")


def restar(a: Image.Image, b: Image.Image) -> np.ndarray:
    """The change of each pixel, from 0 to 255: the mean of its three colors, after a blur."""
    fa, fb = (np.asarray(i.filter(ImageFilter.GaussianBlur(RADIO)), float) for i in (a, b))
    return np.abs(fa - fb).mean(2)


def zonas(mapa: np.ndarray, umbral: float) -> list[list[int]]:
    """The boxes [x0, y0, x1, y1] of what goes over the threshold, from largest to smallest."""
    marcado, _ = ndimage.label(ndimage.binary_opening(mapa > umbral))
    cajas = []
    for i, (filas, columnas) in enumerate(ndimage.find_objects(marcado), 1):
        area = int((marcado[filas, columnas] == i).sum())
        if area > mapa.size * MINIMO:
            cajas.append((area, [columnas.start, filas.start, columnas.stop, filas.stop]))
    return [caja for _, caja in sorted(cajas, reverse=True)]


def comprobar_bulto(por_umbral: dict[int, list[list[int]]]) -> None:
    """What the page says about the retouch: at HABITUAL, nothing shows up; at UMBRAL, the lump and nothing else."""
    if por_umbral[HABITUAL]:
        raise ValueError(f"en el retoque, con umbral {HABITUAL} sale {por_umbral[HABITUAL]}, y no tenía que salir nada")
    for umbral, cajas in por_umbral.items():
        es_bulto = len(cajas) == 1 and all(abs(v * 1920 / ANCHO - b) <= HOLGURA for v, b in zip(cajas[0], BULTO))
        if not es_bulto and (umbral == UMBRAL or len(cajas) == 1):
            raise ValueError(f"en el retoque, con umbral {umbral} sale {cajas}, y tenía que salir solo el bulto")


def generar(fuentes: Path, destino: Path, puertas: dict) -> None:
    xmp = procedencia.xmp(procedencia.marca("resta"))
    imagenes = {nombre: preparar(fuentes / FOTOGRAMAS / fichero, destino / f"{nombre}.webp", xmp) for nombre, fichero in IMAGENES.items()}
    pares = []
    for id_, antes, despues, registro in PARES:
        mapa = restar(imagenes[antes], imagenes[despues])
        por_umbral = {u: zonas(mapa, u) for u in UMBRALES}
        if id_ == "retoque":
            comprobar_bulto(por_umbral)
        pares.append({"id": id_, "antes": antes, "despues": despues, "registro": registro, "zonas": list(por_umbral.values())})
        print(f"resta: {id_}, diferencia media {mapa.mean():.1f}, zonas por umbral { {u: len(z) for u, z in por_umbral.items()} }")
    datos = {"ancho": ANCHO, "alto": ALTO, "radio": RADIO, "umbrales": list(UMBRALES), "habitual": HABITUAL, "umbral": UMBRAL, "pares": pares}
    (destino / "datos.json").write_text(json.dumps(datos, separators=(",", ":")), encoding="utf-8")
