# /// script
# dependencies = ["numpy", "opencv-python-headless", "pillow"]
# ///
"""Which one is the same person?: three frames from takes of act II, each one as a draft and in two upscales, and
how close each upscaler stays to the draft.

Leaves in the destination, for each case, three pictures of 1920×1076 (<case>-1.webp, -2 and -3), with the
provenance mark; and datos.json: the order of each case, which is the answer, the area where the magnifier
starts, and the two averages.

The file names do not say which is which. The draft is 480p and is enlarged here, with Lanczos, because each
browser enlarges in its own way.

Needs ffmpeg and, for the mark, node.
"""

import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

import procedencia

TOMAS = Path("ejecuciones/20261004-115906-s1929/video/final/II/rehacer/tomas")
# In the order of the page: the case, the take, the frame (from 0), the area of the magnifier and what each picture is.
CASOS = [
    ("p44", "E-U-P44a-bombin", 48, (1540, 90, 220, 220), ("seedvr2", "original", "topaz")),
    ("p42", "E-K-P42-c", 60, (730, 30, 300, 300), ("topaz", "seedvr2", "original")),
    ("p03", "A-P03-canon", 48, (1090, 60, 220, 220), ("original", "topaz", "seedvr2")),
]
FICHERO = {"original": "{}.mp4", "seedvr2": "{}-seedvr2.mp4", "topaz": "{}-topaz.mp4"}
ANCHO, ALTO = 1920, 1076         # without the bottom 4 px
CALIDAD = 90

COMPARADAS = 27                  # the takes of the act that have all three versions
CADA, FOTOGRAMAS = 4, 24         # of each take, one frame in 4, up to 24
BORRADOR = (854, 480)
BORDE = 8                        # px at the edge that are not looked at


def leer(video: Path, filtro: str, cuantos: int, formato: str, medidas: tuple[int, int]) -> np.ndarray:
    r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(video), "-vf", filtro, "-fps_mode", "passthrough",
                        "-frames:v", str(cuantos), "-f", "rawvideo", "-pix_fmt", formato, "-"], capture_output=True, check=True)
    ancho, alto = medidas
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, alto, ancho, *((3,) if formato == "rgb24" else ()))


def fotograma(video: Path, n: int) -> Image.Image:
    filtro = f"select=eq(n\\,{n}),scale={ANCHO}:1080:flags=lanczos,crop={ANCHO}:{ALTO}:0:0"
    [imagen] = leer(video, filtro, 1, "rgb24", (ANCHO, ALTO))
    return Image.fromarray(imagen)


def parecido(borrador: np.ndarray, escalado: np.ndarray) -> float:
    """PSNR in dB, with the upscale already scaled down and aligned with the draft: both programs shift the picture a
    little."""
    encaje = np.eye(2, 3, dtype=np.float32)
    _, encaje = cv2.findTransformECC(borrador, escalado, encaje, cv2.MOTION_AFFINE,
                                     (cv2.TERM_CRITERIA_COUNT | cv2.TERM_CRITERIA_EPS, 50, 1e-5), None, 5)
    encajado = cv2.warpAffine(escalado.astype(np.float32), encaje, BORRADOR, borderMode=cv2.BORDER_REPLICATE,
                              flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP)
    dentro = (slice(BORDE, -BORDE),) * 2
    return 10 * np.log10(255**2 / np.mean((borrador[dentro] - encajado[dentro].astype(float)) ** 2))


def medir(carpeta: Path, toma: str) -> dict[str, float]:
    """The mean closeness of each upscale of a take to its draft, in luma and at 480p."""
    ancho, alto = BORRADOR
    def luma(que: str) -> np.ndarray:
        filtro = f"select=not(mod(n\\,{CADA})),scale={ancho}:{alto}:flags=area"
        return leer(carpeta / FICHERO[que].format(toma), filtro, FOTOGRAMAS, "gray", BORRADOR)
    borrador = luma("original")
    return {que: float(np.mean([parecido(*par) for par in zip(borrador, luma(que), strict=True)])) for que in ("topaz", "seedvr2")}


def generar(fuentes: Path, destino: Path, puertas: dict) -> None:
    carpeta, xmp = fuentes / TOMAS, procedencia.xmp(procedencia.marca("lupa"))
    casos = []
    for caso, toma, n, zona, orden in CASOS:
        peso = 0
        for k, que in enumerate(orden, 1):
            fichero = destino / f"{caso}-{k}.webp"
            fotograma(carpeta / FICHERO[que].format(toma), n).save(fichero, "WEBP", quality=CALIDAD, method=6, xmp=xmp)
            peso += fichero.stat().st_size
        casos.append({"id": caso, "zona": zona, "orden": orden})
        print(f"lupa: {caso}, fotograma {n}, {peso / 1e6:.2f} MB")

    tomas = [t for t in sorted(p.name.removesuffix("-topaz.mp4") for p in carpeta.glob("*-topaz.mp4"))
             if all((carpeta / f.format(t)).is_file() for f in FICHERO.values())]
    if len(tomas) != COMPARADAS:
        raise ValueError(f"hay {len(tomas)} tomas con las tres versiones, y los textos hablan de {COMPARADAS}")
    cv2.setNumThreads(1)          # there is already one take per thread
    with ThreadPoolExecutor() as hilos:
        notas = list(hilos.map(lambda t: medir(carpeta, t), tomas))
    if ganan := [t for t, nota in zip(tomas, notas) if nota["seedvr2"] >= nota["topaz"]]:
        raise ValueError(f"los textos dicen que Topaz se parece más en todas, y no en {', '.join(ganan)}")
    media = {que: round(float(np.mean([nota[que] for nota in notas])), 1) for que in ("topaz", "seedvr2")}
    print(f"lupa: PSNR medio con el borrador en {len(tomas)} tomas, {media}")
    (destino / "datos.json").write_text(json.dumps({"casos": casos, "psnr": {"tomas": len(tomas), **media}}), encoding="utf-8")
