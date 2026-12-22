"""Poly Haven models (CC0) in a local cache: the .blend and its textures, verified with md5.

Usage: python assets/polyhaven.py wooden_table_02 painted_wooden_chair_01 …   (also imported from Blender)
"""

import hashlib
import json
import sys
import urllib.request
from pathlib import Path

API = "https://api.polyhaven.com"
CACHE = Path(__file__).resolve().parent / "cache"


def _leer(url: str) -> bytes:
    peticion = urllib.request.Request(url, headers={"User-Agent": "lorca-animatica"})
    with urllib.request.urlopen(peticion, timeout=120) as r:
        return r.read()


def archivos(info: dict, resolucion: str = "1k") -> list:
    """(relative path, url, md5) of the textures and, last, of the .blend: if a download is cut off, no .blend is left."""
    b = info["blend"][resolucion]["blend"]
    return [(ruta, d["url"], d["md5"]) for ruta, d in b.get("include", {}).items()] + \
           [(b["url"].rsplit("/", 1)[1], b["url"], b["md5"])]


def descargar(asset: str, resolucion: str = "1k", cache: Path = CACHE, leer=_leer) -> Path:
    carpeta = cache / asset / resolucion
    blend = carpeta / f"{asset}_{resolucion}.blend"
    if blend.exists():
        return blend
    for ruta, url, md5 in archivos(json.loads(leer(f"{API}/files/{asset}")), resolucion):
        datos = leer(url)
        if hashlib.md5(datos).hexdigest() != md5:
            raise ValueError(f"{asset}: el md5 de {ruta} no cuadra (descarga cortada o cambiada)")
        destino = carpeta / ruta
        destino.parent.mkdir(parents=True, exist_ok=True)
        temporal = destino.with_name(destino.name + ".tmp")
        temporal.write_bytes(datos)
        temporal.replace(destino)
    return blend


MAPAS = ("Diffuse", "nor_gl", "Rough")


def archivos_textura(info: dict, resolucion: str = "1k") -> list:
    salida = []
    for mapa in MAPAS:
        formatos = info[mapa][resolucion]
        d = formatos.get("jpg") or formatos["png"]
        salida.append((mapa, d["url"].rsplit("/", 1)[1], d["url"], d["md5"]))
    return salida


def descargar_textura(asset: str, resolucion: str = "1k", cache: Path = CACHE, leer=_leer) -> dict:
    """Color, normal (GL) and roughness of a Poly Haven texture; `listo.json` is written last, so an
    interrupted download is repeated in full the next time."""
    carpeta = cache / "texturas" / asset / resolucion
    listo = carpeta / "listo.json"
    if listo.exists():
        return {m: carpeta / n for m, n in json.loads(listo.read_text(encoding="utf-8")).items()}
    nombres = {}
    for mapa, nombre, url, md5 in archivos_textura(json.loads(leer(f"{API}/files/{asset}")), resolucion):
        datos = leer(url)
        if hashlib.md5(datos).hexdigest() != md5:
            raise ValueError(f"{asset}: el md5 de {nombre} no cuadra (descarga cortada o cambiada)")
        carpeta.mkdir(parents=True, exist_ok=True)
        temporal = carpeta / (nombre + ".tmp")
        temporal.write_bytes(datos)
        temporal.replace(carpeta / nombre)
        nombres[mapa] = nombre
    listo.write_text(json.dumps(nombres), encoding="utf-8")
    return {m: carpeta / n for m, n in nombres.items()}


if __name__ == "__main__":
    for a in sys.argv[1:]:
        print(descargar_textura(a[10:]) if a.startswith("--textura=") else descargar(a))
