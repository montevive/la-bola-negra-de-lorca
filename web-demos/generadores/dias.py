"""The agent's 22 days, action by action, taken from the log of the published run.

Leaves datos.json in the destination:

    `dias`    for each day: number, date, kind, weather, who was there, what had been spent when it closed, and its actions
    `total`   actions and spending of the run

For each action: the tool, a one-line summary in both languages (textos/dias.json, written by hand reading each
note), what had been spent so far and, if it wrote something, the whole text in Spanish, in parts ({"nota": …,
"pieza": …}). When it looked something up in its notebook or its manuscript, what it got back is not kept. The
ones the program rejected have `rechazada` and the answer it got.
"""

import json
import re
from pathlib import Path

import bitacora
import rutas

SIMULACION = Path("ejecuciones/20261004-115906-s1929")

# What the agent wrote with each tool: each part and the field of its input, in order. The ones that are missing
# only look things up.
ESCRITO = {
    "anotar_en_cuaderno": {"nota": "texto"},
    "actualizar_plan": {"titulo": "titulo_trabajo", "subtitulo": "subtitulo", "argumento": "argumento", "estructura": "estructura",
                        "personajes": "personajes", "motivo": "motivo"},
    "escribir_pieza": {"nota": "nota", "pieza": "texto"},
    "revisar_pieza": {"nota": "nota"},
    "escribir_otra_cosa": {"carta": "texto"},
    "leer_en_voz_alta": {"previas": "palabras_previas"},
    "terminar_jornada": {"resumen": "resumen", "manana": "plan_manana"},
    "dar_por_terminada": {"justificacion": "justificacion"},
}
CONSULTAS = {"ver_manuscrito", "ver_cuaderno", "evaluar_estado"}


def palabras(accion: dict) -> int | None:
    """How many words the text it has just written or revised has, counted by the program."""
    if accion["nombre"] in ("escribir_pieza", "revisar_pieza"):
        return json.loads(accion["texto"])["palabras"]
    if accion["nombre"] == "escribir_otra_cosa":
        return int(re.search(r"\((\d+) palabras\)", accion["texto"])[1])
    return None


def una(accion: dict, resumen: dict) -> dict:
    nombre = accion["nombre"]
    if nombre != resumen["h"]:
        raise ValueError(f"día {accion['dia']}: el resumen es de {resumen['h']} y la acción, {nombre}: {resumen['es']}")
    sale = {"herramienta": nombre, "resumen": {"es": resumen["es"], "en": resumen["en"]}, "usd": accion["usd"]}
    if nombre not in CONSULTAS:
        sale["texto"] = {parte: accion["entrada"][campo].strip() for parte, campo in ESCRITO[nombre].items()}
    if accion["es_error"]:
        return sale | {"rechazada": True, "respuesta": bitacora.en_dos_idiomas(accion["texto"])}
    n = palabras(accion)
    return sale | ({"palabras": n} if n else {})


def generar(fuentes: Path, destino: Path, puertas: dict) -> None:
    registro = bitacora.leer(fuentes / SIMULACION)
    hechas = bitacora.acciones(registro)
    cierres = {linea["dia"]: linea["datos"]["usd_total"] for linea in registro if linea["tipo"] == "fin_dia"}
    resumenes = json.loads((rutas.TEXTOS / "dias.json").read_text(encoding="utf-8"))
    tiempo = json.loads((rutas.TEXTOS / "azar.en.json").read_text(encoding="utf-8"))["tiempo"]
    if len(resumenes) != len(cierres):
        raise ValueError(f"hay resúmenes de {len(resumenes)} días y la simulación tiene {len(cierres)}")

    dias = []
    for n, suyos in enumerate(resumenes, 1):
        del_dia = [a for a in hechas if a["dia"] == n]
        if len(del_dia) != len(suyos):
            raise ValueError(f"día {n}: {len(suyos)} resúmenes para {len(del_dia)} acciones")
        c = json.loads((fuentes / SIMULACION / "dias" / f"{n:03}" / "circunstancias.json").read_text(encoding="utf-8"))
        dias.append({"n": n, "fecha": c["fecha"], "tipo": c["tipo"], "tiempo": {"es": c["tiempo"], "en": tiempo[c["tiempo"]]},
                     "presentes": c["presentes"], "usd": cierres[n], "acciones": [una(a, r) for a, r in zip(del_dia, suyos)]})
    datos = {"dias": dias, "total": {"acciones": len(hechas), "usd": cierres[len(dias)]}}
    (destino / "datos.json").write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"dias: {len(dias)} días, {len(hechas)} acciones")
