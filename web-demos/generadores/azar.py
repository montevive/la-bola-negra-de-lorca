"""The agent's generator of days: what the browser needs to roll the 22 days again.

Leaves datos.json in the destination, with four parts:

    `config`       what the generator uses from the config.json of the published run
    `calendario`   config/calendario.toml, cut down to those 22 days
    `registro`     the 22 days as the run saved them, to compare them with the ones that come out here
    `en`           the translation of every text that can come up (textos/azar.en.json)
"""

import json
import tomllib
from datetime import date
from pathlib import Path

import rutas

TRADUCCION = rutas.TEXTOS / "azar.en.json"
SIMULACION = Path("ejecuciones/20261004-115906-s1929")
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
DE_SIMULACION = ["semilla", "fecha_inicio", "lugar", "tipo_dia_inicial", "probabilidad_suceso", "dias_sin_repetir_suceso", "meses_calor"]
DE_ANCLA = ["fecha", "anual", "tipo", "presentes", "texto"]          # without the source: the demo does not show it


def recortar(calendario: dict, primero: date, ultimo: date) -> dict:
    """The calendar from `primero` to `ultimo`. All the people stay, in their order: each one uses up a roll, whether
    they come or not."""
    meses = [MESES[m - 1] for m in range(primero.month, ultimo.month + 1)]
    return {
        "ancla": [{k: a[k] for k in DE_ANCLA if k in a} for a in calendario["ancla"] if primero <= a["fecha"] <= ultimo],
        "persona": calendario["persona"],
        "tiempo": {mes: calendario["tiempo"][mes] for mes in meses},
        "tipos": calendario["tipos"],
        "sucesos": calendario["sucesos"],
    }


def comprobar_traduccion(calendario: dict, ingles: dict) -> None:
    hay = {
        "tipos": calendario["tipos"].values(),
        "tiempo": [t for mes in calendario["tiempo"].values() for t in mes],
        "sucesos": [a["texto"] for a in calendario["ancla"]] + calendario["sucesos"]["lista"],
        "personas": [p["nombre"] for p in calendario["persona"]],
    }
    faltan = [texto for grupo, textos in hay.items() for texto in textos if not ingles[grupo].get(texto)]
    if faltan:
        raise ValueError(f"falta en {TRADUCCION.name}: {'; '.join(faltan)}")


def generar(fuentes: Path, destino: Path, puertas: dict) -> None:
    config = json.loads((fuentes / SIMULACION / "config.json").read_text(encoding="utf-8"))
    dias = [json.loads(f.read_text(encoding="utf-8")) for f in sorted((fuentes / SIMULACION / "dias").glob("*/circunstancias.json"))]
    entero = tomllib.loads((fuentes / "config" / "calendario.toml").read_text(encoding="utf-8"))
    calendario = recortar(entero, *(date.fromisoformat(d["fecha"]) for d in (dias[0], dias[-1])))
    ingles = json.loads(TRADUCCION.read_text(encoding="utf-8"))
    comprobar_traduccion(calendario, ingles)
    datos = {
        "config": {
            "simulacion": {k: config["simulacion"][k] for k in DE_SIMULACION},
            "limites": {"max_dias": config["limites"]["max_dias"]},
            "cupos": config["cupos"],
            "markov": config["markov"],
        },
        "calendario": calendario,
        "registro": [{k: d[k] for k in ("tipo", "presentes", "tiempo", "sucesos")} for d in dias],
        "en": ingles,
    }
    (destino / "datos.json").write_text(json.dumps(datos, ensure_ascii=False, default=str, separators=(",", ":")), encoding="utf-8")
    print(f"azar: {len(dias)} días")
