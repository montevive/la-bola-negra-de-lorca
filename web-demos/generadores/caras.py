# /// script
# dependencies = ["numpy", "pillow"]
# ///
"""How many actresses are there?: twelve faces of the Sister and how alike they are according to ArcFace.

Leaves in the destination the faces, cropped and numbered (1.webp to 12.webp, with the provenance mark), and
datos.json: the width of each one in its frame, the 12 × 12 matrix of their similarities, rounded to two
decimals, and how many pairs would be doubtful without choosing the best frame of each shot. The vectors of each
face, which come from film/review/identidad.py, are not published.

They are six shots of each group. Of the three frames of each shot, this is the one most like the reference face
of its group: a close-up of the first woman, and the character sheet, which is the second.

Needs node, for the mark.
"""

import json
from pathlib import Path

import numpy as np
from PIL import Image

import procedencia

ARCFACE = Path("research_notes/taller-pelicula/arcface")
MEDIDAS = "I1v2-run/identidad.json"
# In the order of the page, which shuffles the two groups and keeps apart the ones that are almost the same. In
# all of them, the largest face.
FOTOGRAMAS = ["11_P12_0", "45_P47_2", "41_P43_2", "36_P38_0", "52_P54_2", "05_P06_2",
              "30_P32_1", "09_P10_2", "48_P50_0", "43_P45_1", "17_P19_0", "50_P52_0"]
LADO, CALIDAD = 240, 82
ANCHO_MINIMO, DUDOSO = 90, (0.2, 0.3)      # with fewer pixels, ArcFace is no use; the limits are those of caras.mjs


def recortar(imagen: Image.Image, caja: list[int]) -> Image.Image:
    """The square as tall as the face: with almost no background, which would give away the scene each one comes from."""
    x0, y0, x1, y1 = caja
    lado = max(x1 - x0, y1 - y0)
    x, y = (x0 + x1 - lado) // 2, (y0 + y1 - lado) // 2
    if x < 0 or y < 0 or x + lado > imagen.width or y + lado > imagen.height * 476 / 480:    # the bottom 4 px are not shown
        raise ValueError(f"la cara {caja} se sale del fotograma")
    return imagen.crop((x, y, x + lado, y + lado)).resize((LADO, LADO), Image.LANCZOS)


def sin_elegir(medidas: dict) -> dict:
    """How many pairs would be doubtful with all the faces of those twelve shots, and not only the best one of each."""
    planos = {f.split("_")[1] for f in FOTOGRAMAS}
    todas = [max(caras, key=lambda c: c["ancho"]) for f, caras in medidas.items() if caras and f.split("_")[1] in planos]
    v = np.array([c["emb"] for c in todas if c["ancho"] >= ANCHO_MINIMO])
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    parecidos = (v @ v.T)[np.triu_indices(len(v), 1)]
    return {"parejas": len(parecidos), "dudosas": int(((parecidos >= DUDOSO[0]) & (parecidos <= DUDOSO[1])).sum())}


def generar(fuentes: Path, destino: Path, puertas: dict) -> None:
    xmp = procedencia.xmp(procedencia.marca("caras"))
    medidas = json.loads((fuentes / ARCFACE / MEDIDAS).read_text(encoding="utf-8"))
    caras = [max(medidas[f"I1v2/{f}.jpg"], key=lambda c: c["ancho"]) for f in FOTOGRAMAS]
    for n, (fotograma, cara) in enumerate(zip(FOTOGRAMAS, caras), 1):
        imagen = Image.open(fuentes / ARCFACE / "jpg/I1v2" / f"{fotograma}.jpg").convert("RGB")
        recortar(imagen, cara["caja"]).save(destino / f"{n}.webp", "WEBP", quality=CALIDAD, method=6, xmp=xmp)
    vectores = np.array([c["emb"] for c in caras])
    vectores /= np.linalg.norm(vectores, axis=1, keepdims=True)
    matriz = np.round(vectores @ vectores.T, 2) + 0.0      # + 0.0: so that no −0 comes out
    datos = {"anchos": [c["ancho"] for c in caras], "matriz": matriz.tolist(), "conTodas": sin_elegir(medidas)}
    (destino / "datos.json").write_text(json.dumps(datos, separators=(",", ":")), encoding="utf-8")
    fuera = matriz[~np.eye(len(caras), dtype=bool)]
    print(f"caras: {len(caras)}, de {min(datos['anchos'])} a {max(datos['anchos'])} px de ancho; parecidos de {fuera.min()} a {fuera.max()}")
