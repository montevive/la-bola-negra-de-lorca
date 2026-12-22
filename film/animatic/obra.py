"""The text of the play: the lines of each scene in obra_final.md and what is spoken of a line."""

import re
from pathlib import Path

ORDINALES = {"primero": 1, "segundo": 2, "tercero": 3}
ROMANOS = {1: "I", 2: "II", 3: "III"}
RE_REPLICA = re.compile(r"^([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ ]*?)\.\s+(.*)$")


def hablado(texto: str) -> str:
    """What is spoken: without italic stage directions (*(…)* or *…*) or extra spaces."""
    return " ".join(re.sub(r"\*[^*]*\*", " ", texto).split())


def replicas(ruta: Path) -> dict:
    """{scene: {(NAME, spoken text)}}, with the scene as «I-2», «II» or «III-1»."""
    por_cuadro: dict = {}
    acto = cuadro = None
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if m := re.match(r"^## Acto (\w+)", linea):
            acto, cuadro = ORDINALES[m.group(1)], None
            continue
        if m := re.match(r"^#### Cuadro (\w+)", linea):
            cuadro = ORDINALES[m.group(1)]
            continue
        m = RE_REPLICA.match(linea.strip())
        if acto is None or not m:
            continue
        nombre_cuadro = ROMANOS[acto] + (f"-{cuadro}" if cuadro else "")
        por_cuadro.setdefault(nombre_cuadro, set()).add((" ".join(m.group(1).split()), hablado(m.group(2))))
    return por_cuadro
