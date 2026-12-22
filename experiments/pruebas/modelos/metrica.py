"""Approximate Spanish verse syllable count: synalepha, diphthong, hiatus and oxytone/paroxytone/proparoxytone ending."""

import itertools
import re

FUERTES = set("aeoáéó")
ACENTUADAS = set("áéíóú")
VOCAL = "aeiouáéíóú"
LLANA_SI_TERMINA = tuple("aeiouns")


def _nucleos(palabra: str) -> list[str]:
    p = palabra.lower()
    p = re.sub(r"(?<=[qg])u(?=[eiéí])", "", p).replace("ü", "u")
    if p == "y":
        return ["i"]
    p = re.sub(r"y$", "i", p)
    nucleos = []
    for grupo in re.findall(f"[{VOCAL}]+", p):
        actual = grupo[0]
        for a, b in itertools.pairwise(grupo):
            fuerte_a = a in FUERTES or a in "íú"
            fuerte_b = b in FUERTES or b in "íú"
            if fuerte_a and fuerte_b:
                nucleos.append(actual)
                actual = b
            else:
                actual += b
        nucleos.append(actual)
    return nucleos or ["?"]


def _tonica(palabra: str, nucleos: list[str]) -> int:
    for i, n in enumerate(nucleos):
        if set(n) & ACENTUADAS:
            return i
    if len(nucleos) == 1:
        return 0
    return len(nucleos) - 2 if palabra.lower().endswith(LLANA_SI_TERMINA) else len(nucleos) - 1


def palabras(verso: str) -> list[str]:
    return re.findall(r"[a-záéíóúüñ]+", verso.lower())


def silabas(verso: str) -> int:
    ps = palabras(verso)
    if not ps:
        return 0
    total = sum(len(_nucleos(p)) for p in ps)
    for a, b in itertools.pairwise(ps):
        if a[-1] in VOCAL + "y" and (b == "y" or re.match(r"h?[aeiouáéíóú]", b)):
            total -= 1
    ultima = ps[-1]
    nucleos = _nucleos(ultima)
    desde_final = len(nucleos) - 1 - _tonica(ultima, nucleos)
    return total + (1 if desde_final == 0 else -1 if desde_final >= 2 else 0)


def asonancia(verso: str) -> str:
    ps = palabras(verso)
    if not ps:
        return ""
    nucleos = _nucleos(ps[-1])
    t = _tonica(ps[-1], nucleos)

    def vocal(n: str) -> str:
        fuerte = [c for c in n if c in FUERTES or c in "íú"] or [n[-1]]
        return fuerte[0].translate(str.maketrans("áéíóú", "aeiou"))

    tonica = vocal(nucleos[t])
    if t == len(nucleos) - 1:
        return tonica
    final = vocal(nucleos[-1]).replace("i", "e").replace("u", "o")
    return f"{tonica}-{final}"


def versos(poema: str) -> list[str]:
    lineas = [re.sub(r"[*_#]|\(estribillo\)", "", l, flags=re.IGNORECASE).strip().rstrip("\\").strip() for l in poema.splitlines()]
    no_vacias = [i for i, l in enumerate(lineas) if l]
    if len(no_vacias) > 2 and no_vacias[1] > no_vacias[0] + 1:
        no_vacias = no_vacias[1:]
    # «…oooOOOooo…» is the ornament that separates poems in the corpus, not a line of verse
    return [lineas[i] for i in no_vacias if palabras(lineas[i]) and not re.fullmatch(r"[.… ]*o+O+[oO ]*o+[.… ]*", lineas[i])]


def romance(poema: str, asonante: str) -> dict:
    vs = versos(poema)
    pares = vs[1::2]
    return {
        "versos": len(vs),
        "octosilabos": sum(silabas(v) == 8 for v in vs),
        "pares_asonantes": sum(asonancia(v) == asonante for v in pares),
        "pares": len(pares),
    }
