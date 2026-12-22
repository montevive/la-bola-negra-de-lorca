"""Blind sheet: the texts of several models for the same prompt, unnamed and shuffled; the key goes separately.
It drops the corpus ornament «…oooOOOooo…», which the LoRA learned, and the titles and Markdown emphasis that
only the other models use: both would give the model away."""

import random
import re
import string

from ajuste_fino.limpieza import sin_adornos


def sin_marcas(texto: str) -> str:
    sin_titulos = re.sub(r"^#+ +", "", sin_adornos(texto), flags=re.M)
    return re.sub(r"\*{1,2}([^*\n]+)\*{1,2}", r"\1", sin_titulos)


def hoja_ciega(resultados: dict[str, list[dict]], semilla: int) -> tuple[str, dict]:
    azar = random.Random(semilla)
    modelos = sorted(resultados)
    por_id = {m: {r["id"]: r for r in resultados[m]} for m in modelos}
    ids = [r["id"] for r in resultados[modelos[0]]]
    partes, clave = ["# Hoja ciega\n\nPara cada encargo, ordena los textos de mejor a peor y anota por qué.\n"], {}
    for n, id_ in enumerate(ids, 1):
        orden = modelos[:]
        azar.shuffle(orden)
        clave[id_] = {string.ascii_uppercase[i]: m for i, m in enumerate(orden)}
        partes.append(f"## Encargo {n}\n\n> {por_id[modelos[0]][id_]['encargo']}\n")
        for letra, m in clave[id_].items():
            partes.append(f"### {letra}\n\n{sin_marcas(por_id[m][id_]['texto']).strip()}\n")
    return "\n".join(partes), clave
