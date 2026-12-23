# /// script
# dependencies = ["pillow"]
# ///
"""The ball that falls (act II): what the Blender simulation recorded, frame by frame, and the take of the film.

Leaves in the destination datos.json (positions in millimeters and the camera of the shot), toma.mp4 with its
poster toma.webp, and movimiento.mp4 and espera.webp, recorded from the page's viewer with capturar-bola.mjs.

The record says where the center of the table is, but not how much it turns. To find out, the simulation is run
again without rendering anything: it takes a couple of seconds and, if it does not match the recorded one, the
generator stops.

The take has the provenance mark inside. The captures of the simulation do not: they are not made by a model.

Needs Blender, ffmpeg, node and Chrome. BLENDER says where Blender is, if it is not in the usual place on a Mac.
"""

import json
import os
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

import procedencia

AQUI = Path(__file__).resolve().parent
REHACER = Path("ejecuciones/20261004-115906-s1929/video/final/II/rehacer")
BLENDER = os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")
FPS, FOTOGRAMAS = 24, 120
ANCHO, ALTO = 1920, 1080         # those of the take, which are also those of the calibrated camera
RECORTE = [4, 0, 1912, 1076]     # x, y, width and height: without the bottom 4 px, and as many at the sides to stay at 16:9
CINE = f"crop={RECORTE[2]}:{RECORTE[3]}:{RECORTE[0]}:{RECORTE[1]},scale=854:480"
LIMPIO = ["-map_metadata", "-1", "-map_chapters", "-1", "-fflags", "+bitexact", "-flags:v", "+bitexact"]
GIRO = """
import bpy, json, math, sys
escena, mesa, giro = bpy.context.scene, bpy.data.objects["mesa"], []
for f in range(1, escena.frame_end + 1):
    escena.frame_set(f)
    giro.append(math.degrees(mesa.matrix_world.to_euler().z))
json.dump(giro, open(sys.argv[-1] + "/giro.json", "w"))
"""


def ejecutar(*orden, **opciones) -> None:
    r = subprocess.run([str(o) for o in orden], capture_output=True, text=True, **opciones)
    if r.returncode:
        raise RuntimeError(f"{Path(str(orden[0])).name} ha fallado:\n{(r.stdout + r.stderr)[-2000:]}")


def ffmpeg(*orden) -> None:
    ejecutar("ffmpeg", "-hide_banner", "-nostdin", "-v", "error", "-y", *orden)


def numeros(cosa) -> list[float]:
    """All the numbers in a list or a dictionary, in order."""
    if isinstance(cosa, (dict, list)):
        return [n for c in (cosa.values() if isinstance(cosa, dict) else cosa) for n in numeros(c)]
    return [cosa]


def girar(simulacion: Path, registro: dict) -> list[float]:
    """The degrees the table has turned in each frame, from running the simulation again with the same numbers."""
    with tempfile.TemporaryDirectory() as tmp:
        pasos = json.loads((simulacion / "final5.json").read_text(encoding="utf-8"))
        (Path(tmp) / "pasos.json").write_text(json.dumps(pasos | {"render": False}))
        # From the folder of the simulation, which is only read: without that first command, Python would leave its cache there.
        ejecutar(BLENDER, "-b", "--python-exit-code", "1", "--python-expr", "import sys; sys.dont_write_bytecode = True",
                 "-P", simulacion / "escena.py", "--python-expr", GIRO, "--", f"{tmp}/pasos.json", tmp, cwd=simulacion)
        otra = json.loads((Path(tmp) / "registro.json").read_text())
        giro = json.loads((Path(tmp) / "giro.json").read_text())
    a, b = numeros(registro), numeros(otra)
    if len(a) != len(b) or max(abs(x - y) for x, y in zip(a, b)) > 0.0005:
        raise ValueError("la simulación no sale como la grabada: el giro de la mesa no valdría")
    return giro


def en_milimetros(registro: dict, giro: list[float], camara: dict) -> dict:
    """What the page draws. The table, in tenths of a millimeter from where it was and hundredths of a degree."""
    mm = lambda punto: [round(v * 1000) for v in punto]
    x0, y0, _ = registro["mesa"][0]
    datos = {
        "fps": FPS,
        "mesa": [[round((x - x0) * 10000), round((y - y0) * 10000), round(g * 100)] for (x, y, _), g in zip(registro["mesa"], giro)],
        "bolas": {nombre: [mm(p) for p in pista] for nombre, pista in registro["bolas"].items()},
        "cadera": [mm(p) for p in registro["cadera"]],
        # Hip, knee, ankle and toe: the first three points of the leg and the one of the foot.
        "piernas": {lado: [mm([v for p in puntos[:3] for v in p] + pie) for puntos, pie in zip(registro[f"pierna{lado}"], registro[f"pie{lado}"])]
                    for lado in "LR"},
        "camara": {"f": round(camara["f"], 2), "R": [[round(v, 6) for v in fila] for fila in camara["R"]], "t": [round(v, 5) for v in camara["tvec"]],
                   "ancho": ANCHO, "alto": ALTO, "recorte": RECORTE},
    }
    largos = {len(pista) for pista in [datos["mesa"], datos["cadera"], *datos["bolas"].values(), *datos["piernas"].values()]}
    if largos != {FOTOGRAMAS}:
        raise ValueError(f"tenían que ser {FOTOGRAMAS} fotogramas, y hay pistas de {largos}")
    return datos


def a_webp(png: Path, xmp: bytes = b"") -> None:
    """Replaces a PNG with its WebP, next to it and with the same name."""
    with Image.open(png) as imagen:
        imagen.convert("RGB").save(png.with_suffix(".webp"), quality=82, method=6, xmp=xmp)
    png.unlink()


def generar(fuentes: Path, destino: Path, puertas: dict) -> None:
    rehacer = fuentes / REHACER
    simulacion, toma = rehacer / "simulacion-P53-v5", rehacer / "tomas" / "U-P53-v8-1080.mp4"    # the one in the film
    registro = json.loads((simulacion / "registro-final5.json").read_text(encoding="utf-8"))
    camara = json.loads((simulacion / "camara.json").read_text(encoding="utf-8"))
    datos = en_milimetros(registro, girar(simulacion, registro), camara)
    (destino / "datos.json").write_text(json.dumps(datos, separators=(",", ":")), encoding="utf-8")

    marca = procedencia.marca("bola")
    # No sound, the same frames as the simulation, and a full one every 8, so that the slider moves through it
    # smoothly.
    ffmpeg("-i", toma, "-map", "0:v", "-an", "-frames:v", FOTOGRAMAS, "-vf", CINE, "-c:v", "libx264", "-preset", "slower", "-crf", "23",
           "-g", "8", "-bf", "0", "-pix_fmt", "yuv420p", *LIMPIO, *procedencia.metadatos(marca), "-movflags", "+faststart", destino / "toma.mp4")
    ffmpeg("-i", toma, "-frames:v", "1", "-vf", CINE, destino / "toma.png")
    a_webp(destino / "toma.png", procedencia.xmp(marca))
    ejecutar("node", AQUI / "capturar-bola.mjs", destino)
    a_webp(destino / "espera.png")
    print(f"bola: {FOTOGRAMAS} fotogramas; la mesa acaba girada {datos['mesa'][-1][2] / 100} grados; "
          f"toma.mp4, {(destino / 'toma.mp4').stat().st_size / 1e6:.2f} MB")
