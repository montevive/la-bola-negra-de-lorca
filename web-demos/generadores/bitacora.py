"""Reads the technical log of a run (bitacora_tecnica.jsonl), for the generators that tell what the agent did."""

import json
from collections import deque
from pathlib import Path

import rutas

RESPUESTAS = rutas.TEXTOS / "respuestas.en.json"


def leer(carpeta: Path) -> list[dict]:
    with (carpeta / "bitacora_tecnica.jsonl").open(encoding="utf-8") as lineas:
        return [json.loads(linea) for linea in lineas]


def acciones(bitacora: list[dict]) -> list[dict]:
    """Each action with its result: {dia, nombre, entrada, es_error, texto, usd}.

    The results are written down in the same order as the actions, one by one. `usd` is what the run has spent when
    the action ends: for a reading aloud, it includes what the listeners cost.
    """
    abiertas, hechas, usd = deque(), [], 0.0
    for linea in bitacora:
        datos = linea["datos"]
        if linea["tipo"] == "respuesta":
            usd += datos["usd"]
        elif linea["tipo"] == "herramienta":
            abiertas.append(datos)
        elif linea["tipo"] == "resultado":
            accion = abiertas.popleft()
            if accion["nombre"] != datos["nombre"]:
                raise ValueError(f"día {linea['dia']}: el resultado de {datos['nombre']} no es el de {accion['nombre']}")
            hechas.append({"dia": linea["dia"], "nombre": accion["nombre"], "entrada": accion["entrada"],
                           "es_error": datos["es_error"], "texto": datos["texto"], "usd": round(usd, 6)})
    if abiertas:
        raise ValueError(f"{len(abiertas)} acciones sin resultado")
    return hechas


def en_dos_idiomas(respuesta: str) -> dict:
    """The literal answer of the program and its translation (textos/respuestas.en.json)."""
    ingles = json.loads(RESPUESTAS.read_text(encoding="utf-8"))
    if not ingles.get(respuesta):
        raise ValueError(f"falta en {RESPUESTAS.name}: {respuesta}")
    return {"es": respuesta, "en": ingles[respuesta]}
