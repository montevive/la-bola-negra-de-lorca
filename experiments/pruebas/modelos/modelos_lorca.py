"""Lorca poems as examples: for each prompt, the most similar poems in the corpus (BM25), placed before it.

The alternative to the LoRA: the Gemma base does not learn Lorca in its weights, it reads him in the prompt.
It uses only non-held-out works and short poems, so the model can cope and no evaluation text slips in.
"""

import math
import re
from collections import Counter

INTRO = "Estos son poemas tuyos, para que tengas en el oído tu voz y tu metro:"
# If the prompt asks for one of these forms, only poems with that form in the title serve as examples
FORMAS = ("romance", "canción", "copla", "gacela", "casida", "soleá", "saeta", "baladilla", "nocturno", "oda", "soneto", "elegía")
VACIAS = set("que los las del con por una uno unos unas para como sobre sus más pero sin ese esa este esta qué cuando donde "
             "escribe versos verso tuyo tuya tus".split())


def _palabras(texto: str) -> list[str]:
    return [p for p in re.findall(r"\w+", texto.lower()) if len(p) > 2 and p not in VACIAS]


def _titulo(texto: str) -> str:
    return texto.strip().splitlines()[0].lower()


class Biblioteca:
    def __init__(self, poemas: list[dict], max_versos: int = 60, k1: float = 1.5, b: float = 0.75):
        self.poemas = [p for p in poemas if not p["reservada"] and len([l for l in p["texto"].splitlines() if l.strip()]) <= max_versos + 1]
        self.bolsas = [Counter(_palabras(p["texto"])) for p in self.poemas]
        self.largo_medio = sum(sum(b_.values()) for b_ in self.bolsas) / max(1, len(self.bolsas))
        documentos = Counter(w for b_ in self.bolsas for w in b_)
        n = len(self.bolsas)
        self.idf = {w: math.log(1 + (n - d + 0.5) / (d + 0.5)) for w, d in documentos.items()}
        self.k1, self.b = k1, b

    def _puntos(self, consulta: list[str], bolsa: Counter) -> float:
        largo = sum(bolsa.values())
        return sum(self.idf.get(w, 0) * bolsa[w] * (self.k1 + 1) / (bolsa[w] + self.k1 * (1 - self.b + self.b * largo / self.largo_medio))
                   for w in consulta if w in bolsa)

    def elegir(self, encargo: str, n: int = 2) -> list[dict]:
        consulta = _palabras(encargo)
        candidatos = range(len(self.poemas))
        for forma in FORMAS:
            if re.search(rf"\b{forma}", encargo.lower()):
                con_forma = [i for i in candidatos if forma in _titulo(self.poemas[i]["texto"])]
                if con_forma:
                    candidatos = con_forma
                break
        orden = sorted(candidatos, key=lambda i: -self._puntos(consulta, self.bolsas[i]))
        return [self.poemas[i] for i in orden[:n]]


def con_modelos(encargo: str, poemas: list[dict]) -> str:
    return "\n\n".join([INTRO, *(p["texto"].strip() for p in poemas), "Ahora, un poema nuevo, distinto de estos:", encargo])
