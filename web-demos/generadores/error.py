# /// script
# dependencies = ["pillow"]
# ///
"""Find the mistake: the 16 failed takes of errores.json, cropped and at 854×480, without sound and with the
provenance mark.

Leaves in the destination, for each case, caso-NN.mp4 and its first frame, caso-NN.webp (for the still picture,
only the webp); and datos.json, with what has to be known about each one. The files have a number: the name of
the original would give the mistake away.

errores.json was written by hand, looking at each clip frame by frame:
    `fichero`, `desde`, `hasta`   the take and the seconds that are shown (`hasta` = null: to the end)
    `recorte`                     [x, y, width, height], from 0 to 1; without it, the whole frame minus the bottom 4 px
    `cajas`                       where and when the mistake can be seen, in seconds of the clip and from 0 to 1 inside the crop
    `momento`                     the second at which the clip stops to show it
    `pista`                       what has to be known first, if the mistake depends on what had been asked for
They are the takes and the seconds of the failed takes at the end of the film, with the same crops. Six have one
more crop of ours: in the whole frame, at this size, the mistake could not be made out.

Needs ffmpeg and, for the mark, node.
"""

import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

import procedencia

FINAL = Path("ejecuciones/20261004-115906-s1929/video/final")
CASOS = Path(__file__).with_name("errores.json")
FPS, ANCHO, ALTO = 24, 854, 480
TOPE = 500_000                   # bytes of a clip
CALIDADES = range(21, 34)        # crf, from best to worst: it keeps the first one that fits
SIN_BANDA = "crop=846:476:4:0"   # the bottom 4 px of the 480p takes, and as many at the sides
MODELO = {".mp4": "Seedance 2.5", ".png": "Nano Banana Pro"}


def ejecutar(*orden) -> str:
    r = subprocess.run([str(o) for o in orden], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"{orden[0]} ha fallado:\n{r.stderr[-2000:]}")
    return r.stdout


def encuadre(caso: dict) -> str:
    recorte = caso.get("recorte")
    corta = "crop=iw*{2}:ih*{3}:iw*{0}:ih*{1}".format(*recorte) if recorte else SIN_BANDA
    return f"{corta},scale={ANCHO}:{ALTO}:flags=lanczos,setsar=1"


def comprimir(caso: dict, original: Path, salida: Path, marca: str) -> int:
    """The clip, with the best quality that fits in TOPE. Without B-frames and with a whole one every half second, so
    that moving one frame at a time is immediate."""
    fin = "" if caso["hasta"] is None else f":end_frame={round(caso['hasta'] * FPS)}"
    filtro = f"trim=start_frame={round(caso['desde'] * FPS)}{fin},setpts=PTS-STARTPTS,{encuadre(caso)}"
    for crf in CALIDADES:
        ejecutar("ffmpeg", "-v", "error", "-nostdin", "-y", "-i", original, "-map", "0:v:0", "-an", "-vf", filtro,
                 "-c:v", "libx264", "-preset", "slower", "-crf", crf, "-g", FPS // 2, "-bf", 0, "-pix_fmt", "yuv420p",
                 "-map_metadata", "-1", "-map_chapters", "-1", "-fflags", "+bitexact", "-flags:v", "+bitexact",
                 *procedencia.metadatos(marca), "-movflags", "+faststart", salida)
        if salida.stat().st_size <= TOPE:
            return crf
    raise ValueError(f"{caso['id']} no cabe en {TOPE} bytes ni con crf {crf}")


def primer_fotograma(caso: dict, origen: Path, filtro: str, salida: Path, marca: str) -> None:
    png = salida.with_suffix(".png")
    ejecutar("ffmpeg", "-v", "error", "-nostdin", "-y", "-i", origen, "-vf", filtro, "-frames:v", 1, png)
    with Image.open(png) as imagen:
        imagen.convert("RGB").save(salida, "WEBP", quality=78, method=6, xmp=procedencia.xmp(marca))
    png.unlink()


def generar(fuentes: Path, destino: Path, puertas: dict) -> None:
    marcas = {tipo: procedencia.marca("error", modelo) for tipo, modelo in MODELO.items()}

    def uno(caso: dict) -> dict:
        original = fuentes / FINAL / caso["fichero"]
        marca, clip, cartel = marcas[original.suffix], destino / f"{caso['id']}.mp4", destino / f"{caso['id']}.webp"
        datos = {k: caso[k] for k in ("id", "spoiler", "pista", "fallo", "momento", "cajas") if k in caso}
        if original.suffix == ".png":
            primer_fotograma(caso, original, encuadre(caso), cartel, marca)
            print(f"error: {caso['id']}, imagen, {cartel.stat().st_size / 1000:.0f} KB")
            return datos
        crf = comprimir(caso, original, clip, marca)
        primer_fotograma(caso, clip, "null", cartel, marca)
        fotogramas = int(ejecutar("ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames", "-of", "csv=p=0", clip))
        print(f"error: {caso['id']}, {fotogramas} fotogramas, crf {crf}, {clip.stat().st_size / 1000:.0f} KB y {cartel.stat().st_size / 1000:.0f} del cartel")
        return {**datos, "fotogramas": fotogramas}

    with ThreadPoolExecutor(4) as hilos:
        casos = list(hilos.map(uno, json.loads(CASOS.read_text(encoding="utf-8"))))
    datos = {"fps": FPS, "ancho": ANCHO, "alto": ALTO, "casos": casos}
    (destino / "datos.json").write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
