"""Edits the animatic: rendered shots, voices, sound effects, subtitles and overlay text; the whole play; planos.md.

ffmpeg on this machine has neither drawtext nor subtitles: the labels are drawn with Pillow frame by frame.
"""

import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile
from PIL import Image, ImageDraw, ImageFont

FPS, SR = 24, 48000
def primera_que_exista(rutas: list) -> str:
    """The first font found on this machine (the Mac or the GPU machine, which runs Linux)."""
    return next((r for r in rutas if Path(r).exists()), rutas[-1])


FUENTES = ["/System/Library/Fonts/Helvetica.ttc",
           "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
           "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
FUENTES_TITULO = ["/System/Library/Fonts/Supplemental/Georgia Italic.ttf",
                  "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"]      # not italic, but it comes with ffmpeg on Debian
FUENTE, FUENTE_TITULO = primera_que_exista(FUENTES), primera_que_exista(FUENTES_TITULO)
OFF_DB, LUFS = -8.0, -16.0
QUEDA = 0.25          # the subtitle stays on screen after the voice


def etiqueta(cuadro: str) -> str:
    return cuadro.replace("-", ".")


def mmss(t: float) -> str:
    m, s = divmod(int(t), 60)
    return f"{m:02d}:{s:02d}"


def subtitulo_en(cal: dict, t: float) -> str | None:
    for r in cal["replicas"]:
        if r["inicio"] <= t < r["fin"] + QUEDA:
            return f"{r['nombre']}: {r['texto']}"
    return None


def sobreimpresion(cal: dict, t: float) -> str:
    plano = next((p for p in reversed(cal["planos"]) if p["inicio"] <= t + 1e-6), cal["planos"][0])
    return f"{etiqueta(cal['cuadro'])} · P{plano['n']} · {mmss(t)}"


def envolver(texto: str, fuente, ancho: float, dibujo) -> list:
    lineas, actual = [], ""
    for palabra in texto.split():
        prueba = f"{actual} {palabra}".strip()
        if actual and dibujo.textlength(prueba, font=fuente) > ancho:
            lineas.append(actual)
            actual = palabra
        else:
            actual = prueba
    return lineas + ([actual] if actual else [])


def rotular(img: Image.Image, subtitulo: str | None, sello: str) -> None:
    d = ImageDraw.Draw(img)
    ancho, alto = img.size
    fuente, pequena = ImageFont.truetype(FUENTE, alto // 26), ImageFont.truetype(FUENTE, alto // 40)
    d.text((ancho - 16, 12), sello, font=pequena, fill=(255, 255, 255), anchor="ra", stroke_width=2, stroke_fill=(0, 0, 0))
    if subtitulo:
        lineas = envolver(subtitulo, fuente, ancho * 0.84, d)
        paso = alto // 22
        y = alto - 24 - len(lineas) * paso
        for linea in lineas:
            d.text((ancho / 2, y), linea, font=fuente, fill=(255, 255, 255), anchor="ma", stroke_width=3, stroke_fill=(0, 0, 0))
            y += paso


def leer_audio(ruta: Path) -> np.ndarray:
    datos = subprocess.run(["ffmpeg", "-v", "error", "-i", str(ruta), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                           capture_output=True, check=True).stdout
    return np.frombuffer(datos, dtype=np.float32).copy()


def colocar(pista: np.ndarray, x: np.ndarray, t: float) -> None:
    i = int(round(t * SR))
    j = min(len(pista), i + len(x))
    if j > i:
        pista[i:j] += x[: j - i]


def paso_bajo(x: np.ndarray, corte: float = 2500.0) -> np.ndarray:
    a = float(np.exp(-2 * np.pi * corte / SR))
    y, acumulado = np.empty_like(x), 0.0
    for i, v in enumerate(x):
        acumulado = (1 - a) * v + a * acumulado
        y[i] = acumulado
    return y


def mezcla(cal: dict, raiz: Path) -> np.ndarray:
    pista = np.zeros(int(np.ceil(cal["duracion"] * SR)) + SR, dtype=np.float32)
    for r in cal["replicas"]:
        for v in r["voces"]:
            x = leer_audio(raiz / v["audio"])
            inicio = int(v["recorte"] * SR)
            x = x[inicio: inicio + int((v["duracion"] + QUEDA) * SR)]
            if r["off"]:
                x = paso_bajo(x) * 10 ** (OFF_DB / 20)
            colocar(pista, x, r["inicio"])
    for e in cal["efectos"]:
        colocar(pista, leer_audio(raiz / "efectos" / f"{e['nombre']}.wav") * 10 ** (e["vol"] / 20), e["inicio"])
    return pista[: int(round(cal["duracion"] * SR))]


def normalizar(entrada: Path, salida: Path) -> None:
    """Loudness to −16 LUFS in two passes; a silent track is copied as is."""
    x, _ = soundfile.read(entrada)
    if np.max(np.abs(x)) < 1e-6:
        soundfile.write(salida, x, SR)
        return
    medir = f"loudnorm=I={LUFS}:TP=-1.5:LRA=11:print_format=json"
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(entrada), "-af", medir, "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    m = json.loads(err[err.rindex("{"): err.rindex("}") + 1])
    filtro = (f"loudnorm=I={LUFS}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
              f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(entrada), "-af", filtro, "-ar", str(SR), str(salida)], check=True)


def codificar(salida: Path, wav: Path, ancho: int, alto: int) -> subprocess.Popen:
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{ancho}x{alto}",
                             "-r", str(FPS), "-i", "-", "-i", str(wav), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                             "-crf", "20", "-preset", "veryfast", "-c:a", "aac", "-b:a", "160k", "-ar", str(SR), "-ac", "1",
                             "-shortest", str(salida)], stdin=subprocess.PIPE)


def fotogramas_del_clip(clip: Path, ancho: int, alto: int):
    """The frames of an already rendered shot, one by one, at the size of the edit."""
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(clip), "-vf", f"scale={ancho}:{alto}", "-f", "rawvideo",
                             "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    tam = ancho * alto * 3
    while (datos := proc.stdout.read(tam)) and len(datos) == tam:
        yield Image.frombytes("RGB", (ancho, alto), datos)
    proc.wait()


def montar_cuadro(cal: dict, carpetas: list, raiz: Path, salida: Path, ancho: int = 1280, alto: int = 720) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        bruto, wav = Path(tmp) / "mezcla.wav", Path(tmp) / "normalizada.wav"
        soundfile.write(bruto, mezcla(cal, raiz), SR)
        normalizar(bruto, wav)
        proc = codificar(salida, wav, ancho, alto)
        f = 0
        for carpeta in carpetas:
            for img in fotogramas_del_clip(carpeta / "plano.mp4", ancho, alto):
                t = f / FPS
                rotular(img, subtitulo_en(cal, t), sobreimpresion(cal, t))
                proc.stdin.write(img.tobytes())
                f += 1
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError(f"ffmpeg no pudo montar {salida.name}")


def carton(titulo: str, segundos: float, salida: Path, ancho: int, alto: int) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        img = Image.new("RGB", (ancho, alto))
        ImageDraw.Draw(img).text((ancho / 2, alto / 2), titulo, font=ImageFont.truetype(FUENTE_TITULO, alto // 14),
                                 fill=(235, 235, 235), anchor="mm")
        wav = Path(tmp) / "silencio.wav"
        soundfile.write(wav, np.zeros(int(segundos * SR), dtype=np.float32), SR)
        proc = codificar(salida, wav, ancho, alto)
        for _ in range(int(round(segundos * FPS))):
            proc.stdin.write(img.tobytes())
        proc.stdin.close()
        proc.wait()


def montar_obra(cuadros: list, salida: Path, ancho: int = 1280, alto: int = 720) -> None:
    """Joins the scenes with a 2 s black card with each title. Re-encodes so as not to depend on -c copy."""
    with tempfile.TemporaryDirectory() as tmp:
        lista = []
        for i, (titulo, mp4) in enumerate(cuadros):
            c = Path(tmp) / f"carton{i}.mp4"
            carton(titulo, 2.0, c, ancho, alto)
            lista += [c, Path(mp4).resolve()]
        indice = Path(tmp) / "lista.txt"
        indice.write_text("".join(f"file '{p}'\n" for p in lista), encoding="utf-8")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(indice), "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "veryfast", "-c:a", "aac", "-b:a", "160k",
                        str(salida)], check=True)


def celda(texto: str) -> str:
    return texto.replace("|", "\\|")


def planos_md(cals: list) -> str:
    lineas = ["# Planos de la animática", "",
              "Generado por `animatica.sh planos`. Una fila por plano; el fotograma inicial está en esta carpeta.", ""]
    for cal in cals:
        lineas += [f"## {cal['titulo']}", "", "| Plano | Cámara | Inicio | Dura | Réplicas | Acciones | Fotograma |",
                   "|---|---|--:|--:|---|---|---|"]
        for p in cal["planos"]:
            reps = [celda(f"{r['nombre']}: {r['texto']}") for r in cal["replicas"] if p["inicio"] <= r["inicio"] < p["fin"]]
            accs = [celda(f"{a['persona']}: {a['verbo']} {' '.join(a['nombres'].values())}".strip())
                    for a in cal["acciones"] if not a["auto"] and p["inicio"] <= a["inicio"] < p["fin"]]
            img = f"{cal['cuadro']}-P{p['n']:02d}.png"
            lineas.append(f"| P{p['n']} | {p['camara']} | {mmss(p['inicio'])} | {p['fin'] - p['inicio']:.1f} s | "
                          f"{'<br>'.join(reps)} | {'<br>'.join(accs)} | [{img}]({img}) |")
        lineas.append("")
    return "\n".join(lineas)
