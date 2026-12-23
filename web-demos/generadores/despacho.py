# /// script
# dependencies = ["pillow"]
# ///
"""The study in 3D (scene I-2): the Blender animatic, its script, the voices and the same scene in the film.

Leaves in the destination escena.glb, pistas.bin and pistas.json (made by hornear.py inside Blender), guion.json
(shots and lines in both languages), pelicula.mp4 with its poster pelicula.webp, voz.m4a, and movimiento.mp4 and
espera.webp (recorded from the page's viewer with capturar-despacho.mjs).

`voz.m4a` needs the gate `escucha`; the sound of the film needs `escucha` and `mmaudio`.

The film and the voices have the provenance mark inside. The captures of the 3D set do not: they are not made by
a model.

Needs Blender, ffmpeg, node and Chrome. BLENDER says where Blender is, if it is not in the usual place on a Mac.
"""

import json
import os
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

import procedencia
import rutas

AQUI = Path(__file__).resolve().parent
TRADUCCION = rutas.TEXTOS / "despacho.en.json"
VIDEO = Path("ejecuciones/20261004-115906-s1929/video")
BLENDER = os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")
SR = 48000
COLA = 0.25                      # s that each voice goes on after its last word, as in the animatic
LECTURA = 17                     # characters per second at which a subtitle can be read without rushing
LECTURA_MAX = 18.5               # two one-line speeches leave no more room; over this, the text has to be shorter
CINE = "crop=1912:1076:4:0,scale=640:360"   # without the bottom 4 px, and as many at the sides to stay at 16:9
LIMPIO = ["-map_metadata", "-1", "-map_chapters", "-1", "-fflags", "+bitexact", "-flags:v", "+bitexact", "-flags:a", "+bitexact"]
DE_LA_PELICULA = ["Seedance 2.5", "Wan 2.2 Animate", "GPT Image 2.5", "Nano Banana Pro"]   # takes, and the frames they start from
DE_SU_SONIDO = ["MMAudio"]                        # effects and ambience; the little bell comes from a take, and Seedance is already there
DEL_CARTEL = ["Seedance 2.5", "GPT Image 2.5"]    # those of shot 1, the one seen on arrival
DE_LA_ANIMATICA = ["Seed Audio"]                  # its voices
CARTEL = 3.6                     # second of the animatic seen on arrival: INICIO in despacho.js


def ejecutar(*orden) -> subprocess.CompletedProcess:
    r = subprocess.run([str(o) for o in orden], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"{Path(str(orden[0])).name} ha fallado:\n{(r.stdout + r.stderr)[-2000:]}")
    return r


def ffmpeg(*orden) -> str:
    return ejecutar("ffmpeg", "-hide_banner", "-nostdin", "-y", *orden).stderr


def hacer_guion(calendario: dict, cortes: list[float], traduccion: list[dict]) -> dict:
    """The shots with their time in the animatic (a) and in the film (p), and the lines with their translation."""
    if len(cortes) != len(calendario["planos"]):
        raise ValueError(f"{len(calendario['planos'])} planos y {len(cortes)} cortes")
    planos, p = [], 0.0
    for plano, dura in zip(calendario["planos"], cortes):
        planos.append({"n": plano["n"], "cam": plano["camara"], "a0": round(plano["inicio"], 3), "a1": round(plano["fin"], 3),
                       "p0": round(p, 3), "p1": round(p + dura, 3)})
        p += dura
    if [r["texto"] for r in calendario["replicas"]] != [t["es"] for t in traduccion]:
        raise ValueError(f"{TRADUCCION.name} no lleva las réplicas de este cuadro, en orden y sin tocar el castellano")
    replicas = []
    siguientes = [r["inicio"] for r in calendario["replicas"][1:]] + [calendario["duracion"]]
    for r, t, hueco in zip(calendario["replicas"], traduccion, siguientes):
        # It stays as long as it takes to read it in the longer language, without running into the next one.
        leer = max(1.2, len(t["es"]) / LECTURA, len(t["en"]) / LECTURA)
        fin = min(hueco, max(r["fin"] + COLA, r["inicio"] + leer))
        if len(t["en"]) / (fin - r["inicio"]) > LECTURA_MAX:
            raise ValueError(f"no da tiempo a leer «{t['en']}»: {len(t['en']) / (fin - r['inicio']):.1f} caracteres por segundo")
        replicas.append({"quien": r["personaje"], "es": t["es"], "en": t["en"], "i": round(r["inicio"], 3), "f": round(fin, 3)})
    return {"duracion": round(calendario["duracion"], 3), "planos": planos, "replicas": replicas}


def hornear(blend: Path, destino: Path) -> None:
    """Geometry and motion. Blender opens the .blend and does not save it."""
    ejecutar(BLENDER, "-b", blend, "--python-exit-code", "1", "--python", AQUI / "hornear.py", "--", destino, "2")


def mezclar_voces(calendario: dict, carpeta: Path, salida: Path) -> None:
    """All the voices of the animatic in one track, at −16 LUFS, the loudness of the animatic and of the film."""
    entradas, filtros = [], []
    for r in calendario["replicas"]:
        inicio = r["inicio"]
        for v in r["voces"]:
            k = len(filtros)
            desde = round(v["recorte"] * SR)
            entradas += ["-i", carpeta / v["audio"]]
            filtros.append(f"[{k}:a]aresample={SR},aformat=channel_layouts=mono,asetpts=N/SR/TB,"
                           f"atrim=start_sample={desde}:end_sample={desde + round((v['duracion'] + COLA) * SR)},"
                           f"asetpts=N/SR/TB,adelay={round(inicio * SR)}S:all=1[v{k}]")
            inicio += v["duracion"]
    # A silence from start to end marks the zero: without it, the mix would start at the first voice.
    voces = "".join(f"[v{k}]" for k in range(len(filtros)))
    grafo = (f"anullsrc=r={SR}:cl=mono,atrim=end={calendario['duracion']}[silencio];" + ";".join(filtros)
             + f";[silencio]{voces}amix=inputs={len(filtros) + 1}:normalize=0:duration=first")
    with tempfile.TemporaryDirectory() as tmp:
        bruta = Path(tmp) / "voz.wav"
        ffmpeg("-v", "error", *entradas, "-filter_complex", grafo, "-c:a", "pcm_f32le", bruta)
        medir = "loudnorm=I=-16:TP=-1.5:LRA=11"
        m = json.loads(re.search(r"\{[^{}]*\}", ffmpeg("-i", bruta, "-af", f"{medir}:print_format=json", "-f", "null", "-"))[0])
        filtro = (f"{medir}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
                  f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample={SR}")
        marca = procedencia.metadatos(procedencia.marca("despacho", *DE_LA_ANIMATICA))
        ffmpeg("-v", "error", "-i", bruta, "-af", filtro, "-ac", "1", "-c:a", "aac", "-b:a", "64k", *LIMPIO, *marca, "-movflags", "+faststart", salida)


def a_webp(png: Path, xmp: bytes = b"") -> None:
    """Replaces a PNG with its WebP, next to it and with the same name."""
    with Image.open(png) as imagen:
        imagen.convert("RGB").save(png.with_suffix(".webp"), quality=82, method=6, xmp=xmp)
    png.unlink()


def codificar_pelicula(cuadro: Path, destino: Path, cartel: float, con_sonido: bool) -> None:
    sonido = ["-map", "0:a", "-c:a", "aac", "-b:a", "80k", "-ac", "2"] if con_sonido else ["-an"]
    marca = procedencia.metadatos(procedencia.marca("despacho", *DE_LA_PELICULA, *(DE_SU_SONIDO if con_sonido else [])))
    ffmpeg("-v", "error", "-i", cuadro, "-map", "0:v", *sonido, "-vf", CINE, "-c:v", "libx264", "-preset", "slower", "-crf", "24.5",
           "-maxrate", "700k", "-bufsize", "1400k", "-g", "48", "-pix_fmt", "yuv420p", *LIMPIO, *marca,
           "-movflags", "+faststart", destino / "pelicula.mp4")
    ffmpeg("-v", "error", "-ss", f"{cartel:.3f}", "-i", cuadro, "-frames:v", "1", "-vf", CINE, destino / "pelicula.png")
    a_webp(destino / "pelicula.png", procedencia.xmp(procedencia.marca("despacho", *DEL_CARTEL)))


def generar(fuentes: Path, destino: Path, puertas: dict) -> None:
    v = fuentes / VIDEO
    animatica, cuadro = v / "animatica" / "salida" / "I-2", v / "final" / "I-2-v3"   # the version in the film
    calendario = json.loads((animatica / "calendario.json").read_text(encoding="utf-8"))
    cortes = [float(linea.split()[1]) for linea in (cuadro / "sonido-cortes.txt").read_text().splitlines() if linea.strip()]
    guion = hacer_guion(calendario, cortes, json.loads(TRADUCCION.read_text(encoding="utf-8")))
    con_voz = puertas.get("escucha") is True
    guion["sonido"] = ["voz", "pelicula"] if con_voz and puertas.get("mmaudio") is True else ["voz"] if con_voz else []
    plano = next(p for p in guion["planos"] if CARTEL < p["a1"])
    if plano["n"] != 1:
        raise ValueError(f"el cartel es del plano {plano['n']}: DEL_CARTEL dice los modelos del 1")
    cartel = plano["p0"] + (CARTEL - plano["a0"]) / (plano["a1"] - plano["a0"]) * (plano["p1"] - plano["p0"])

    with ThreadPoolExecutor() as hilos:
        tareas = [hilos.submit(hornear, animatica / "I-2-eevee-480p.blend", destino),
                  hilos.submit(codificar_pelicula, cuadro / "I-2-v3-sonido.mp4", destino, cartel, "pelicula" in guion["sonido"])]
        if con_voz:
            tareas.append(hilos.submit(mezclar_voces, calendario, v / "animatica", destino / "voz.m4a"))
        for tarea in tareas:
            tarea.result()
    guion["mb"] = round((destino / "pelicula.mp4").stat().st_size / 1e6)
    (destino / "guion.json").write_text(json.dumps(guion, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    ejecutar("node", AQUI / "capturar-despacho.mjs", destino)
    a_webp(destino / "espera.png")
    print(f"despacho: {len(guion['planos'])} planos, {len(guion['replicas'])} réplicas, sonido: {', '.join(guion['sonido']) or 'ninguno'}")
