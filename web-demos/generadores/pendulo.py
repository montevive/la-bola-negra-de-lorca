# /// script
# dependencies = ["numpy", "opencv-python-headless", "pillow"]
# ///
"""The pendulum that stops: four clips of the same clock, by the frames that were given to the model, and what is
measured in them.

Leaves in the destination the four clips at 960×544 (<condition>.mp4), without sound and with the provenance
mark; reloj.webp, the first frame, which is the same in all four; and datos.json, with the measures of the
original videos, at 1920×1088:

    `recorrido`   how far the disk of the pendulum goes from side to side, in pixels of a 1920-wide picture
    `ciclos`      how many times per second it goes and comes back; null if it does not move even one pixel
    `horas`, `minutos`   the angle of each hand at the start and at the end, in degrees from the XII
    `acerca`      how much the clock grows between the first frame and the last

So that the camera does not count, each frame is first moved onto the first one, using the points they share
(SIFT) and leaving out the dial and the window of the pendulum. The disk is searched for with the template of
the first frame. The hands, by their shadow on a ring of the dial that both go through and that does not touch
the numbers.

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

TOMAS = Path("ejecuciones/20261004-115906-s1929/video/final/I-1/rehacer/tomas")
# In the order of the page: which frames were tied down, the clip and its seed.
CONDICIONES = [("primero", "s42", 42), ("tres", "k3-s7", 7), ("dos", "k2f10-s42", 42), ("sesenta", "k2f06-s42", 42)]
FPS, ANCHO, ALTO = 24, 960, 544
TOPE = 700_000                   # bytes of a clip
CALIDADES = range(20, 34)        # crf, from best to worst: it keeps the first one that fits

# The clock, in the strip x 560–1300, y 0–1080 of the first frame.
TIRA = np.s_[:1080, 560:1300]
MARCO = (150, 20, 620, 1000)                    # the case of the clock: x0, y0, x1, y1
CENTRO, ESFERA = (378, 328), 100                # the axis of the hands and the radius of the dial
VENTANA = (262, 455, 488, 835)                  # where the pendulum can be seen
DISCO, BUSCAR = (318, 690, 432, 800), (266, 660, 486, 830)
ARO = range(60, 74, 2)                          # radii at which the hands are searched for
AL_EMPEZAR = {"horas": 123.0, "minutos": 1.0}   # four o'clock sharp, by eye


def ejecutar(*orden) -> None:
    r = subprocess.run([str(o) for o in orden], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"{orden[0]} ha fallado:\n{r.stderr[-2000:]}")


def leer(video: Path) -> list[np.ndarray]:
    lector, tiras = cv2.VideoCapture(str(video)), []
    if lector.get(cv2.CAP_PROP_FPS) != FPS:
        raise ValueError(f"{video.name} no va a {FPS} fotogramas por segundo")
    while True:
        hay, fotograma = lector.read()
        if not hay:
            return tiras
        tiras.append(cv2.cvtColor(fotograma, cv2.COLOR_BGR2GRAY)[TIRA])


def medir(video: Path) -> dict:
    tiras = leer(video)
    primera = tiras[0]
    fijo = np.zeros_like(primera)               # the wood, which is what does not move
    cv2.rectangle(fijo, MARCO[:2], MARCO[2:], 255, -1)
    cv2.circle(fijo, CENTRO, ESFERA, 0, -1)
    cv2.rectangle(fijo, VENTANA[:2], VENTANA[2:], 0, -1)
    sift, parejas = cv2.SIFT_create(4000), cv2.BFMatcher()
    puntos0, senas0 = sift.detectAndCompute(primera, fijo)
    x0, y0, x1, y1 = DISCO
    plantilla = primera[y0:y1, x0:x1].astype(np.float32)
    grados = np.arange(0, 360, 0.5)
    aguja = dict(AL_EMPEZAR)
    disco, angulos, escalas = [], [], []
    for tira in tiras:
        puntos, senas = sift.detectAndCompute(tira, None)
        buenas = [a for a, b in parejas.knnMatch(senas0, senas, k=2) if a.distance < 0.7 * b.distance]
        matriz, _ = cv2.estimateAffinePartial2D(np.float32([puntos[p.trainIdx].pt for p in buenas]),
                                                np.float32([puntos0[p.queryIdx].pt for p in buenas]), ransacReprojThreshold=2.5)
        escalas.append(1 / np.hypot(matriz[0, 0], matriz[1, 0]))
        quieta = cv2.warpAffine(tira, matriz, tira.shape[::-1], flags=cv2.INTER_CUBIC)

        bx0, by0, bx1, by1 = BUSCAR
        parecido = cv2.matchTemplate(quieta[by0:by1, bx0:bx1].astype(np.float32), plantilla, cv2.TM_CCOEFF_NORMED)
        _, _, _, (x, y) = cv2.minMaxLoc(parecido)
        if not 0 < x < parecido.shape[1] - 1:
            raise ValueError(f"{video.name}: el péndulo se sale de donde se busca")
        a, b, c = parecido[y, x - 1:x + 2]
        disco.append(x + (a - c) / (2 * (a - 2 * b + c)))      # the maximum, between one pixel and the next

        aro = [cv2.remap(quieta, (CENTRO[0] + r * np.sin(np.radians(grados))).astype(np.float32)[None],
                         (CENTRO[1] - r * np.cos(np.radians(grados))).astype(np.float32)[None], cv2.INTER_LINEAR)[0] for r in ARO]
        sombra = 255 - np.mean(aro, axis=0)
        sombra = np.clip(sombra - np.percentile(sombra, 60) - 25, 0, None)
        for cual, estaba in aguja.items():
            lejos = (grados - estaba + 180) % 360 - 180
            cerca = np.abs(lejos) < 9
            if sombra[cerca].sum() > 0:
                aguja[cual] = estaba + (lejos[cerca] * sombra[cerca]).sum() / sombra[cerca].sum()
        angulos.append(dict(aguja))

    n = np.arange(len(disco))
    recorrido = float(np.ptp(disco))
    vaiven = np.array(disco) - np.polyval(np.polyfit(n, disco, 1), n)
    espectro = np.abs(np.fft.rfft(vaiven * np.hanning(len(n)), 4096))
    return {
        "recorrido": round(recorrido, 1),
        "ciclos": round(float(np.fft.rfftfreq(4096, 1 / FPS)[espectro.argmax()]), 2) if recorrido >= 1 else None,
        **{cual: [round(float(angulos[i][cual]), 1) for i in (0, -1)] for cual in aguja},
        "acerca": round(float(escalas[-1]), 2),
    }


def comprimir(original: Path, salida: Path, marca: str) -> int:
    """The clip, with the best quality that fits in TOPE, and a whole frame every half second: when you change from one
    to another, you come in halfway."""
    for crf in CALIDADES:
        ejecutar("ffmpeg", "-v", "error", "-nostdin", "-y", "-i", original, "-map", "0:v:0", "-an",
                 "-vf", f"scale={ANCHO}:{ALTO}:flags=lanczos,setsar=1", "-c:v", "libx264", "-preset", "slower", "-crf", crf,
                 "-g", FPS // 2, "-pix_fmt", "yuv420p", "-map_metadata", "-1", "-map_chapters", "-1",
                 "-fflags", "+bitexact", "-flags:v", "+bitexact", *procedencia.metadatos(marca), "-movflags", "+faststart", salida)
        if salida.stat().st_size <= TOPE:
            return crf
    raise ValueError(f"{salida.name} no cabe en {TOPE} bytes ni con crf {crf}")


def generar(fuentes: Path, destino: Path, puertas: dict) -> None:
    marca = procedencia.marca("pendulo")
    originales = [fuentes / TOMAS / f"P46-pendulo-ltx-{clip}.mp4" for _, clip, _ in CONDICIONES]
    with ThreadPoolExecutor(4) as hilos:
        medidas = list(hilos.map(medir, originales))
    condiciones = []
    for (id_, _, semilla), original, medida in zip(CONDICIONES, originales, medidas):
        clip = destino / f"{id_}.mp4"
        crf = comprimir(original, clip, marca)
        condiciones.append({"id": id_, "semilla": semilla, **medida})
        print(f"pendulo: {id_}, crf {crf}, {clip.stat().st_size / 1000:.0f} KB; {medida}")
    png = destino / "reloj.png"
    ejecutar("ffmpeg", "-v", "error", "-nostdin", "-y", "-i", destino / f"{CONDICIONES[0][0]}.mp4", "-frames:v", 1, png)
    with Image.open(png) as imagen:
        imagen.convert("RGB").save(destino / "reloj.webp", "WEBP", quality=80, method=6, xmp=procedencia.xmp(marca))
    png.unlink()
    datos = {"ancho": ANCHO, "alto": ALTO, "condiciones": condiciones}
    (destino / "datos.json").write_text(json.dumps(datos, separators=(",", ":")), encoding="utf-8")
