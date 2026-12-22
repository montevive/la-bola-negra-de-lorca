"""Which works by Lorca go into the fine-tuning, which are held out for evaluation and which are left out."""

from dataclasses import dataclass
from pathlib import Path

from agente_lorca.corpus import leer_front_matter, normalizar
from ajuste_fino.limpieza import limpiar

RESERVADAS = {normalizar(t) for t in ("Diván del Tamarit", "Doña Rosita la soltera o El lenguaje de las flores", "Santa Lucía y San Lázaro")}
FUERA_TITULOS = {normalizar(t) for t in ("Seis poemas gallegos", "Cantares populares")}
FUERA_GENEROS = {"Biografía", "Documento", "Música"}


@dataclass(frozen=True)
class Pieza:
    libro: str
    archivo: str
    titulo: str
    genero: str
    tipo: str
    texto: str
    reservada: bool

    @property
    def id(self) -> str:
        return f"{self.libro}/{self.archivo.removesuffix('.md')}"


def entra(libro: str, meta: dict) -> bool:
    genero, tipo, titulo = meta.get("genero"), meta.get("tipo") or "", normalizar(meta.get("titulo") or "")
    if genero in FUERA_GENEROS or titulo in FUERA_TITULOS or tipo == "Otra versión":
        return False
    if libro == "teatro-completo":
        return genero in ("Teatro", "Cine")
    if libro == "obras-completas-i":
        return genero in ("Poesía", "Prosa") or titulo == normalizar("El maleficio de la mariposa")
    if libro == "obras-completas-ii":
        return titulo == normalizar("Impresiones y paisajes")
    return False


def reservada(meta: dict) -> bool:
    return normalizar(meta.get("titulo") or "") in RESERVADAS


def seleccionar(obras_dir: Path) -> list[Pieza]:
    piezas = []
    for archivo in sorted(obras_dir.glob("*/*.md")):
        meta, cuerpo = leer_front_matter(archivo.read_text())
        libro = archivo.parent.name
        if reservada(meta):
            if libro in ("teatro-completo", "obras-completas-i"):
                piezas.append(Pieza(libro, archivo.name, meta["titulo"], meta["genero"], meta.get("tipo") or "", limpiar(cuerpo), True))
            continue
        if entra(libro, meta):
            piezas.append(Pieza(libro, archivo.name, meta["titulo"], meta["genero"], meta.get("tipo") or "", limpiar(cuerpo), False))
    return piezas
