"""Voices for the lines: what to request from Higgsfield, where each audio file is stored and how long it lasts.

Higgsfield is reachable only from the MCP: this module writes what is missing to voces/pendientes.json, Claude
generates it with generate_audio_batch (seed_audio) and each audio file is stored with registrar() as
voces/<huella>.mp3.
"""

import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

from escaleta import Replica
from obra import hablado

# Reading nuances → seed_audio parameters. Range of speech_rate and loudness_rate: −50 to 100, default 0.
PARAMETROS = {"bajo": {"loudness_rate": -40}, "alto": {"loudness_rate": 40},
              "lento": {"speech_rate": -25}, "rápido": {"speech_rate": 25}}


def parametros(matices: dict) -> dict:
    p: dict = {}
    for clave in sorted(matices):
        p.update(PARAMETROS.get(clave, {}))
    return p


def huella(personaje: str, texto: str, voz: dict, params: dict, toma: int) -> str:
    datos = json.dumps([personaje, texto, voz, params, toma], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(datos.encode()).hexdigest()[:20]


@dataclass
class Peticion:
    huella: str
    personaje: str
    texto: str
    voice_type: str
    voice_id: str
    params: dict
    cuadro: str
    linea: int


def peticiones(esc, reparto) -> list:
    lista = []
    for paso in esc.pasos:
        if not isinstance(paso, Replica):
            continue
        texto, params, toma = hablado(paso.texto), parametros(paso.matices), paso.matices.get("toma", 1)
        for cuerpo in reparto.cuerpos(reparto.buscar(paso.nombre)):
            if not cuerpo.voz:
                raise ValueError(f"«{cuerpo.nombre}» no tiene voz en el reparto: falta el casting")
            lista.append(Peticion(huella(cuerpo.nombre, texto, cuerpo.voz, params, toma), cuerpo.nombre, texto,
                                  cuerpo.voz["tipo"], cuerpo.voz["id"], params, esc.cuadro, paso.linea))
    return lista


def solicitud(p: Peticion) -> dict:
    """The generate_audio_batch params for this line."""
    voz = ({"medias": [{"role": "audio_references", "value": p.voice_id}]} if p.voice_type == "referencia"
           else {"voice_type": p.voice_type, "voice_id": p.voice_id})
    return {"model": "seed_audio", "format": "mp3", "prompt": p.texto, **voz, **p.params}


class Indice:
    def __init__(self, carpeta: Path):
        self.carpeta, self.ruta = carpeta, carpeta / "indice.json"
        self.datos = json.loads(self.ruta.read_text(encoding="utf-8")) if self.ruta.exists() else {}

    def __contains__(self, h: str) -> bool:
        return h in self.datos and (self.carpeta / f"{h}.mp3").exists()

    def __getitem__(self, h: str) -> dict:
        return {**self.datos[h], "audio": f"{self.carpeta.name}/{h}.mp3"}

    def guardar(self) -> None:
        self.carpeta.mkdir(parents=True, exist_ok=True)
        self.ruta.write_text(json.dumps(self.datos, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")


def pendientes(lista: list, indice: Indice) -> list:
    vistas, faltan = set(), []
    for p in lista:
        if p.huella not in indice and p.huella not in vistas:
            vistas.add(p.huella)
            faltan.append(p)
    return faltan


def escribir_pendientes(lista: list, ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps([{**asdict(p), "solicitud": solicitud(p)} for p in lista], ensure_ascii=False, indent=1),
                    encoding="utf-8")


def medir(audio: Path, umbral_db: int = -40, minimo: float = 0.1) -> tuple:
    """(start, duration) of the voice, without the silence at the beginning or the end."""
    total = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(audio)],
                                 capture_output=True, text=True, check=True).stdout)
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(audio), "-af", f"silencedetect=noise={umbral_db}dB:d={minimo}",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    inicios = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", err)]
    finales = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    inicio, fin = 0.0, total
    if inicios and inicios[0] <= 0.01 and finales:
        inicio = finales[0]
    if inicios and inicios[-1] > inicio + 0.05 and (len(finales) < len(inicios) or finales[-1] >= total - 0.05):
        fin = inicios[-1]
    return round(inicio, 3), round(max(0.1, fin - inicio), 3)


def acortar_pausas(audio: Path, mas_de: float = 0.6, deja: float = 0.45, umbral_db: int = -35) -> float:
    """Shortens to `deja` seconds the silences inside the line that exceed `mas_de` (the synthetic voice sometimes pauses
    1–2 s between two sentences and sounds odd); those at the beginning and the end are left alone. Rewrites the audio and
    returns the seconds removed."""
    total = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(audio)],
                                 capture_output=True, text=True, check=True).stdout)
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(audio), "-af", f"silencedetect=noise={umbral_db}dB:d={mas_de}",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    inicios = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", err)]
    finales = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    cortes = [(i + deja / 2, f - deja / 2) for i, f in zip(inicios, finales) if i > 0.01 and f < total - 0.05]
    if not cortes:
        return 0.0
    quitar = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in cortes)
    with tempfile.TemporaryDirectory() as tmp:
        salida = Path(tmp) / f"a{audio.suffix}"
        codec = ["-codec:a", "libmp3lame", "-q:a", "3"] if audio.suffix == ".mp3" else []
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(audio), "-af", f"aselect='not({quitar})',asetpts=N/SR/TB",
                        *codec, str(salida)], check=True)
        shutil.copyfile(salida, audio)
    return round(sum(b - a for a, b in cortes), 3)


def registrar(carpeta: Path, h: str, origen: str, peticion: dict | None = None, trabajo: str | None = None) -> dict:
    """Saves the audio of a line (local file or URL) as <carpeta>/<h>.mp3 and records it in the index."""
    carpeta.mkdir(parents=True, exist_ok=True)
    destino = carpeta / f"{h}.mp3"
    with tempfile.TemporaryDirectory() as tmp:
        bruto = Path(tmp) / "bruto"
        if origen.startswith(("http://", "https://")):
            subprocess.run(["curl", "-sfL", "-o", str(bruto), origen], check=True)
        else:
            shutil.copyfile(origen, bruto)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(bruto), "-ac", "1", "-ar", "44100",
                        "-codec:a", "libmp3lame", "-q:a", "3", str(destino)], check=True)
    inicio, duracion = medir(destino)
    indice = Indice(carpeta)
    indice.datos[h] = {"recorte": inicio, "duracion": duracion, "trabajo": trabajo,
                       **({k: peticion[k] for k in ("personaje", "texto")} if peticion else {})}
    indice.guardar()
    return indice.datos[h]


MARGEN_FINAL = 0.15      # seconds kept after the last word
PARECIDO_MINIMO = 0.85   # below this, the take is considered doubtful (repeated words, extra sentences)


def normalizar_texto(texto: str) -> str:
    return " ".join(re.sub(r"[^\wáéíóúüñ ]", " ", texto.casefold()).split())


def revisar(carpeta: Path, transcribir) -> list:
    """Listens to the voices not yet checked: stores what is heard and its similarity to the text, and cuts the duration
    where the last word ends (cloned voices sometimes leave noise behind). Returns the doubtful ones from this pass.

    transcribir(ruta) -> (heard text, second at which the last word ends).
    """
    from difflib import SequenceMatcher

    indice = Indice(carpeta)
    nuevas = []
    for h, d in indice.datos.items():
        if "oido" in d or not (carpeta / f"{h}.mp3").exists():
            continue
        nuevas.append(h)
        oido, fin = transcribir(carpeta / f"{h}.mp3")
        d["oido"] = oido
        d["similitud"] = round(SequenceMatcher(None, normalizar_texto(oido), normalizar_texto(d.get("texto", ""))).ratio(), 3)
        if fin + MARGEN_FINAL > d["recorte"] + 0.2:          # an end before the voice starts is not reliable
            d["duracion"] = round(max(0.1, min(d["recorte"] + d["duracion"], fin + MARGEN_FINAL) - d["recorte"]), 3)
    indice.guardar()
    return [{"huella": h, **indice.datos[h]} for h in nuevas if indice.datos[h]["similitud"] < PARECIDO_MINIMO]
