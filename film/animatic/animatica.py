"""The animatic of "La bola negra de Lorca": from the shot list of a scene to its video.

Usage (from the animatic folder):  ./animatica.sh <orden> …   (<orden>: command; <cuadro>: scene)
  comprobar <cuadro>                       check the shot list against cast, set, play, gestures and sound effects
  <cuadro> [--eevee [--480p]] [--sin-rotulos] [--personas]   check → voices → timeline → Blender → render → edit
  obra [--eevee]                           every scene that has a shot list, and salida/obra.mp4
  planos [cuadro…]                         the first frame of each shot (EEVEE); with all scenes, also planos.md
  registrar <huella> <archivo|url> [--trabajo ID]   save the voice of a pending line
  revisar                                  listen to the new voices with Whisper: trim end noise, list doubtful ones
--personas: cast members that have a model appear as modeled characters (personas/generar.py).
<cuadro>: I-1, I-2, I-3, II, III-1, III-2 or III-3. If voices are missing it exits with 2 and leaves
voces/pendientes.json.
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import calendario
import choques
import comprobar as comprobacion
import decorado
import escaleta
import labios
import montaje
import obra
import poses
import render
import reparto
import voces

AQUI = Path(__file__).resolve().parent
RAIZ = Path(os.environ.get("ANIMATICA_RAIZ", AQUI))
CUADROS = ["I-1", "I-2", "I-3", "II", "III-1", "III-2", "III-3"]


def ruta_obra(aqui: Path) -> Path:
    """ANIMATICA_OBRA; without it, the play from the simulation or, in the published copy, the one in play/."""
    if "ANIMATICA_OBRA" in os.environ:
        return Path(os.environ["ANIMATICA_OBRA"])
    junto = aqui.parent.parent / "obra_final.md"
    return junto if junto.is_file() else aqui.parent.parent / "play" / "obra_final.md"


OBRA = ruta_obra(AQUI)


def salir(mensaje: str, codigo: int = 1):
    print(mensaje)
    sys.exit(codigo)


def escaleta_de(cuadro: str) -> Path | None:
    rutas = sorted((RAIZ / "escaleta").glob(f"{cuadro}-*.txt"))
    if len(rutas) > 1:
        salir(f"hay {len(rutas)} escaletas para {cuadro} en escaleta/")
    return rutas[0] if rutas else None


def cargar(cuadro: str) -> tuple:
    ruta = escaleta_de(cuadro) or salir(f"no hay escaleta para {cuadro} en escaleta/")
    try:
        esc = escaleta.leer_archivo(ruta)
    except escaleta.ErrorEscaleta as e:
        salir(str(e))
    rep = reparto.cargar(RAIZ / "reparto.yaml")
    ruta_decorado = RAIZ / "decorados" / f"{esc.decorado}.json"
    if not ruta_decorado.exists():
        salir(f"{ruta.name}:1: no existe el decorado «{esc.decorado}» (decorados/{esc.decorado}.json)")
    dec = decorado.cargar(ruta_decorado)
    efectos = {p.stem for p in (RAIZ / "efectos").glob("*.wav")}
    errores = comprobacion.comprobar(esc, rep, dec, obra.replicas(OBRA).get(cuadro, set()), set(poses.GESTOS), efectos)
    if errores:
        salir("\n".join(errores))
    return esc, rep, dec


def voces_de(esc, rep) -> dict:
    try:
        lista = voces.peticiones(esc, rep)
    except ValueError as e:
        salir(str(e))
    indice = voces.Indice(RAIZ / "voces")
    faltan = voces.pendientes(lista, indice)
    if faltan:
        voces.escribir_pendientes(faltan, RAIZ / "voces" / "pendientes.json")
        salir(f"faltan {len(faltan)} voces: están en voces/pendientes.json. Genéralas con Higgsfield y regístralas con "
              "«animatica.sh registrar <huella> <url>».", 2)
    sin_revisar = {p.huella for p in lista if "oido" not in indice.datos[p.huella]}
    if sin_revisar:
        print(f"aviso: {len(sin_revisar)} voces sin revisar; «animatica.sh revisar» las escucha y ajusta su duración")
    por_linea: dict = {}
    for p in lista:
        por_linea.setdefault(p.linea, []).append(indice[p.huella])
    return por_linea


def huella_archivo(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()[:12]


def formato(eevee: bool, p480: bool = False) -> tuple:
    """Suffix of the scene files and video size; at 480p, to review the shots without waiting hours."""
    if not eevee:
        return "", 1280, 720
    return ("-eevee-480p", 854, 480) if p480 else ("-eevee", 1920, 1080)


def modelos(cal: dict) -> list:
    """The .blend files of the character models in the scene; if any is missing, say so before opening Blender."""
    rutas = []
    for nombre, d in cal["personajes"].items():
        if d.get("modelo"):
            ruta = Path(d["modelo"]) if Path(d["modelo"]).is_absolute() else AQUI / d["modelo"]
            if not ruta.exists():
                salir(f"falta el modelo de {nombre}: {ruta}; genéralo con personas/generar.py")
            rutas.append(ruta)
    return rutas


def construir(dec_nombre: str, ruta_cal: Path, blend: Path, eevee: bool, rotulos: bool, tam: tuple,
              personas: bool = False) -> None:
    orden = [render.BLENDER, "-b", str(RAIZ / "decorados" / f"{dec_nombre}.blend"), "--python-exit-code", "1",
             "--python", str(AQUI / "construir.py"), "--", str(ruta_cal), str(blend)]
    orden += (["--eevee"] if eevee else []) + ([] if rotulos else ["--sin-rotulos"]) + ["--tam", f"{tam[0]}x{tam[1]}"]
    orden += ["--personas"] if personas else []
    hecho = subprocess.run(orden, capture_output=True, text=True)
    if hecho.returncode or not blend.exists():
        salir(f"Blender no pudo construir la escena:\n{hecho.stdout[-3000:]}\n{hecho.stderr[-3000:]}")


def preparar(cuadro: str, eevee: bool, rotulos: bool, p480: bool = False, personas: bool = False) -> tuple:
    """Check, compute the timeline and build the .blend of the scene."""
    esc, rep, dec = cargar(cuadro)
    por_linea = voces_de(esc, rep)
    try:
        cal = calendario.calcular(esc, rep, dec, lambda r: por_linea[r.linea])
    except escaleta.ErrorEscaleta as e:
        salir(str(e))
    for aviso in cal["avisos"]:
        print("aviso:", aviso)
    for c in choques.cercanos(cal):
        print(f"aviso: choque: {c['a']} y {c['b']} a {c['minimo']} m en P{c['plano']} ({c['inicio']}–{c['fin']} s)")
    carpeta = RAIZ / "salida" / cuadro
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta_cal = carpeta / "calendario.json"
    ruta_cal.write_text(json.dumps(cal, ensure_ascii=False, indent=1), encoding="utf-8")
    sufijo, *tam = formato(eevee, p480)
    blend = carpeta / f"{cuadro}{sufijo}.blend"
    usadas = modelos(cal) if personas else []
    if personas:
        oidas = labios.oidas_de(cal, RAIZ, lambda rutas: labios.transcriptor()(rutas))   # only if a voice is missing
        energias = {}
        pesos, avisos_labios = labios.calcular(cal, oidas, lambda a: energias.setdefault(a, labios.energia(RAIZ / a)))
        for aviso in avisos_labios:
            print("aviso:", aviso)
        (carpeta / "labios.json").write_text(json.dumps(pesos), encoding="utf-8")
    construir(dec.nombre, ruta_cal, blend, eevee, rotulos, tam, personas)
    extra = "|".join([render.version_codigo(), huella_archivo(RAIZ / "decorados" / f"{dec.nombre}.blend"),
                      "eevee" if eevee else "workbench", str(rotulos)] + (["480p"] if p480 else [])
                     + [f"persona:{huella_archivo(r)}" for r in usadas]
                     + ([f"labios:{huella_archivo(carpeta / 'labios.json')}"] if personas else []))
    return cal, blend, carpeta, extra


def cuadro(nombre: str, eevee: bool = False, rotulos: bool = True, p480: bool = False, personas: bool = False) -> Path:
    cal, blend, carpeta, extra = preparar(nombre, eevee, rotulos, p480, personas)
    sufijo, ancho, alto = formato(eevee, p480)
    sufijo += "-personas" if personas else ""
    carpetas = render.renderizar(cal, blend, carpeta / f"planos{sufijo}", extra)
    salida = RAIZ / "salida" / f"{nombre}{sufijo}.mp4"
    montaje.montar_cuadro(cal, carpetas, RAIZ, salida, ancho, alto)
    print(salida)
    return salida


def obra_entera(eevee: bool) -> None:
    hechos = []
    for c in CUADROS:
        if escaleta_de(c):
            mp4 = cuadro(c, eevee)
            titulo = json.loads((RAIZ / "salida" / c / "calendario.json").read_text(encoding="utf-8"))["titulo"]
            hechos.append((titulo, mp4))
    salida = RAIZ / "salida" / ("obra-eevee.mp4" if eevee else "obra.mp4")
    montaje.montar_obra(hechos, salida, *((1920, 1080) if eevee else (1280, 720)))
    print(salida)


def cuadros_pedidos(resto: list) -> list:
    """The scenes named (all of them if none is named); a name that does not exist is an error."""
    desconocidos = [c for c in resto if c not in CUADROS]
    if desconocidos:
        raise SystemExit(f"no existe el cuadro {', '.join(desconocidos)} (son {', '.join(CUADROS)})")
    return list(resto) or CUADROS


def planos(cuadros: list, personas: bool = False) -> None:
    """First EEVEE frame of each shot (planos/<cuadro>-Pnn.png); with all scenes, also planos.md."""
    destino = RAIZ / "planos"
    destino.mkdir(exist_ok=True)
    cals = []
    for c in cuadros:
        if not escaleta_de(c):
            continue
        cal, blend, _carpeta, _extra = preparar(c, eevee=True, rotulos=False, personas=personas)
        marcos = ",".join(str(round(p["inicio"] * calendario.FPS) + 1) for p in cal["planos"])
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([render.BLENDER, "-b", str(blend), "-o", f"{tmp}/#####", "-F", "PNG", "-f", marcos],
                           check=True, capture_output=True)
            for p in cal["planos"]:
                f = round(p["inicio"] * calendario.FPS) + 1
                shutil.move(Path(tmp) / f"{f:05d}.png", destino / f"{c}-P{p['n']:02d}.png")
        cals.append(cal)
    if cuadros == CUADROS:
        (destino / "planos.md").write_text(montaje.planos_md(cals), encoding="utf-8")
        print(destino / "planos.md")


def registrar(h: str, origen: str, trabajo: str | None) -> None:
    pendientes = RAIZ / "voces" / "pendientes.json"
    lista = json.loads(pendientes.read_text(encoding="utf-8")) if pendientes.exists() else []
    peticion = next((p for p in lista if p["huella"] == h), None)
    entrada = voces.registrar(RAIZ / "voces", h, origen, peticion, trabajo)
    print(f"{h}: {entrada['duracion']:.2f} s")


def transcriptor():
    """Whisper (faster-whisper, "large-v3") on the audio decoded with ffmpeg at 16 kHz."""
    import numpy as np
    from faster_whisper import WhisperModel

    modelo = WhisperModel("large-v3", device="cpu", compute_type="int8")

    def transcribir(ruta: Path) -> tuple:
        crudo = subprocess.run(["ffmpeg", "-v", "error", "-i", str(ruta), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                               capture_output=True, check=True).stdout
        segmentos, _ = modelo.transcribe(np.frombuffer(crudo, dtype=np.float32), language="es", word_timestamps=True)
        palabras = [w for s in segmentos for w in s.words]
        return "".join(w.word for w in palabras).strip(), (palabras[-1].end if palabras else 0.0)

    return transcribir


def revisar() -> None:
    dudosas = voces.revisar(RAIZ / "voces", transcriptor())
    for d in dudosas:
        print(f"dudosa {d['huella']} ({d.get('personaje', '?')}, {d['similitud']:.2f}): «{d.get('texto')}» → se oye «{d['oido']}»")
    print(f"{len(dudosas)} tomas dudosas; para repetir una, añade {{toma 2}} a su réplica en la escaleta")


def main() -> None:
    p = argparse.ArgumentParser(description="The animatic of \"La bola negra de Lorca\"")
    p.add_argument("orden")
    p.add_argument("resto", nargs="*")
    p.add_argument("--eevee", action="store_true")
    p.add_argument("--sin-rotulos", action="store_true")
    p.add_argument("--480p", dest="p480", action="store_true")
    p.add_argument("--trabajo")
    p.add_argument("--personas", action="store_true")
    a = p.parse_args()
    if a.orden == "comprobar":
        cargar(a.resto[0])
        print("escaleta correcta")
    elif a.orden == "obra":
        obra_entera(a.eevee)
    elif a.orden == "planos":
        planos(cuadros_pedidos(a.resto), a.personas)
    elif a.orden == "revisar":
        revisar()
    elif a.orden == "registrar":
        registrar(a.resto[0], a.resto[1], a.trabajo)
    elif a.orden in CUADROS:
        cuadro(a.orden, a.eevee, not a.sin_rotulos, a.p480, a.personas)
    else:
        salir(f"orden desconocida: {a.orden}\n{__doc__}")


if __name__ == "__main__":
    main()
