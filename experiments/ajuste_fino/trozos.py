"""Splits text into windows of at most a given number of words, and books of poems into poems."""

import re

from agente_lorca.corpus import contar_palabras

ENCABEZADO = re.compile(r"^#{1,6} (.+)$", re.M)


def _piezas(parrafo: str, max_palabras: int) -> list[str]:
    if contar_palabras(parrafo) <= max_palabras:
        return [parrafo]
    for separador in (r"\n", r"(?<=[.!?…])\s+"):
        partes = [p for p in re.split(separador, parrafo) if p.strip()]
        if len(partes) > 1:
            return [q for p in partes for q in _piezas(p, max_palabras)]
    palabras = parrafo.split()
    return [" ".join(palabras[i : i + max_palabras]) for i in range(0, len(palabras), max_palabras)]


def ventanas(texto: str, max_palabras: int) -> list[str]:
    salida, actual, cuenta = [], [], 0
    for parrafo in (p.strip() for p in re.split(r"\n\s*\n", texto)):
        if not parrafo:
            continue
        for pieza in _piezas(parrafo, max_palabras):
            n = contar_palabras(pieza)
            if actual and cuenta + n > max_palabras:
                salida.append("\n\n".join(actual))
                actual, cuenta = [], 0
            actual.append(pieza)
            cuenta += n
    if actual:
        salida.append("\n\n".join(actual))
    return salida


def poemas(texto: str) -> list[str]:
    marcas = list(ENCABEZADO.finditer(texto))
    if not marcas:
        return [texto.strip()] if texto.strip() else []
    salida = []
    for i, m in enumerate(marcas):
        siguiente = marcas[i + 1] if i + 1 < len(marcas) else None
        if siguiente and len(siguiente.group(0).split()[0]) > len(m.group(0).split()[0]):
            continue  # a section with subsections: its text is the dedication, not a poem
        fin = siguiente.start() if siguiente else len(texto)
        cuerpo = texto[m.end() : fin].strip()
        if cuerpo:
            salida.append(f"{m.group(1).strip()}\n\n{cuerpo}")
    return salida
