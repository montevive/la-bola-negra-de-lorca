"""Prompt templates: the agent's system prompt (fixed across days), each day's message and the listeners' one."""

from agente_lorca.config import PLANTILLAS_DIR
from agente_lorca.cuaderno import Cuaderno


def _plantilla(nombre: str) -> str:
    return (PLANTILLAS_DIR / nombre).read_text()


def _rellenar(plantilla: str, valores: dict) -> str:
    for clave, valor in valores.items():
        plantilla = plantilla.replace(f"[[{clave}]]", valor)
    return plantilla


def sistema(perfil: str, catalogo: str) -> str:
    return _rellenar(_plantilla("sistema.md"), {"PERFIL": perfil.strip(), "CATALOGO": catalogo})


def oyente() -> str:
    return _plantilla("oyente.md")


def dia(circ: dict, ayer: dict | None, manuscrito, cuaderno, entradas_recientes: int) -> str:
    presentes = circ["presentes_nombres"]
    sucesos = "\n".join(f"- {s}" for s in circ["sucesos"])
    if ayer:
        texto_ayer = f"{ayer['resumen']}\nTu ánimo: {ayer['animo']}. Pensabas hacer hoy: {ayer['plan_manana'] or 'nada en concreto'}."
    elif circ["dia"] == 1:
        texto_ayer = "Ayer seguías en Madrid."
    else:
        texto_ayer = "Ayer no dejaste nada dicho."
    if circ["dia"] == 1:
        cierre = "Es tu primer día en la Huerta. Las cuartillas de *La bola negra* están en el manuscrito. Haz con el día lo que harías tú y ciérralo con terminar_jornada."
    elif circ["ultimo_dia"]:
        cierre = "Hoy es el último día que tienes para la obra. Decide qué haces con ella y cierra el día con terminar_jornada."
    else:
        cierre = "Haz con el día lo que harías tú y ciérralo con terminar_jornada."
    return _rellenar(_plantilla("dia.md"), {
        "FECHA": circ["fecha_larga"].capitalize(),
        "LUGAR": circ["lugar"],
        "NARRACION": circ["narracion"],
        "TIEMPO": circ["tiempo"],
        "PRESENTES": ("Están contigo: " + "; ".join(presentes) + ". Sus identificadores para leerles algo: " + ", ".join(circ["presentes"]) + ".") if presentes else "Hoy no hay nadie contigo.",
        "SUCESOS": sucesos,
        "AYER": texto_ayer,
        "PLAN": manuscrito.plan_texto(),
        "INDICE": manuscrito.indice_texto(),
        "CUADERNO": Cuaderno.formatear(cuaderno.entradas()[-entradas_recientes:]),
        "PENDIENTES": Cuaderno.formatear(cuaderno.pendientes()),
        "CIERRE": cierre,
    }).replace("\n\n\n", "\n\n")
