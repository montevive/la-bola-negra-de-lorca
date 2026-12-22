"""Detects what a generated poem copies verbatim from the corpus: runs of 8 consecutive words and whole lines."""

import re

from agente_lorca.corpus import normalizar


def _palabras(texto: str) -> list[str]:
    return normalizar(texto).split()


class Indice:
    def __init__(self, textos: list[str], n: int = 8):
        self.n = n
        self.grupos: set[tuple[str, ...]] = set()
        self.versos: set[str] = set()
        for t in textos:
            p = _palabras(t)
            self.grupos.update(tuple(p[i : i + n]) for i in range(len(p) - n + 1))
            for linea in t.splitlines():
                v = normalizar(linea)
                if len(v.split()) >= 4:
                    self.versos.add(v)


def copiados(texto: str, indice: Indice) -> dict:
    p = _palabras(texto)
    n = indice.n
    marcas = [i for i in range(len(p) - n + 1) if tuple(p[i : i + n]) in indice.grupos]
    tramos, inicio, fin = [], None, None
    for i in marcas:
        if inicio is not None and i <= fin:
            fin = i + n
        else:
            if inicio is not None:
                tramos.append(" ".join(p[inicio:fin]))
            inicio, fin = i, i + n
    if inicio is not None:
        tramos.append(" ".join(p[inicio:fin]))
    versos = [re.sub(r"^[^\w]+|[^\w]+$", "", l.strip()) for l in texto.splitlines() if normalizar(l) in indice.versos]
    return {"secuencias": tramos, "versos": versos}
