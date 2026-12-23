"""The five runs, compared: the table in the README of the runs, checked against the log of each one. It reads the
Spanish table of our working repository; the one in simulations/README.md has other headings and
leaves out the readings.

Leaves datos.json in the destination:

    `simulaciones`   for each run: seed, model, rules, ending, days, words, readings (and complete ones) and spending
    `minimo`         the words the first three asked for before the play could be declared finished
    `usd`            what the five cost
    `intentos`       the times the run with seed 1931 tried to close the play and could not, with the program's answer

The spending is the real one. The logs of Sonnet put it too high: the program charged cache reads at $0.20 per
million tokens, and the official price is $0.10.
"""

import json
import re
from pathlib import Path

import bitacora

DE_MAS = 0.10 / 1e6          # what was charged in excess for each token read from the cache with Sonnet
FINALES = {"aparcada": "aparcada", "terminada": "terminada", "detenida a mano, sin cerrar": "detenida"}


def numero(celda: str) -> int:
    return int(re.match(r"[\d.]+", celda)[0].replace(".", ""))


def leer_tabla(readme: str) -> list[dict]:
    """The rows of the table, by its heading."""
    filas = [[c.strip() for c in linea.strip("|").split("|")] for linea in readme.splitlines() if linea.startswith("|")]
    return [dict(zip(filas[0], fila, strict=True)) for fila in filas[2:]]


def gasto(registro: list[dict]) -> float:
    respuestas = [linea["datos"] for linea in registro if linea["tipo"] == "respuesta"]
    return sum(r["usd"] - (r["tokens"]["cache_lectura"] * DE_MAS if "sonnet" in r["modelo"] else 0) for r in respuestas)


def comprobar(que: str, tabla, registro) -> None:
    if tabla != registro:
        raise ValueError(f"{que}: la tabla dice {tabla} y la bitácora, {registro}")


def una(fila: dict, config: dict, registro: list[dict], hechas: list[dict]) -> dict:
    """One run. The rules come from its config.json; the words, from the table; the rest is in both places."""
    nombre = fila["Ejecución"]
    lecturas = [a["entrada"]["piezas"] for a in hechas if a["nombre"] == "leer_en_voz_alta" and not a["es_error"]]
    completas = sum("*" in piezas for piezas in lecturas)
    cerrada = [a["entrada"]["decision"] for a in hechas if a["nombre"] == "dar_por_terminada" and not a["es_error"]]
    familia, version = re.fullmatch(r"claude-([a-z]+)-(\d+-\d+)", config["modelo"]["agente"]).groups()
    modelo = f"{familia.capitalize()} {version.replace('-', '.')}"
    dias = sum(linea["tipo"] == "fin_dia" for linea in registro)
    final = FINALES[fila["Final"]]
    comprobar(f"{nombre}, modelo", fila["Modelo"], modelo)
    comprobar(f"{nombre}, semilla", numero(fila["Semilla"]), config["simulacion"]["semilla"])
    comprobar(f"{nombre}, final", final, cerrada[0] if cerrada else "detenida")
    comprobar(f"{nombre}, días", numero(fila["Día"]), dias)
    comprobar(f"{nombre}, lecturas", fila["Lecturas (completas)"], f"{len(lecturas)} ({completas})")
    return {
        "semilla": config["simulacion"]["semilla"], "modelo": modelo,
        "maximo": config["limites"]["max_dias"], "minimo": config["condiciones"].get("exigir_extension", True),
        "final": final, "dias": dias, "palabras": numero(fila["Palabras"]),
        "lecturas": len(lecturas), "completas": completas, "usd": gasto(registro),
    }


def generar(fuentes: Path, destino: Path, puertas: dict) -> None:
    raiz = fuentes / "ejecuciones"
    simulaciones, intentos, minimos = [], [], set()
    for fila in leer_tabla((raiz / "README.md").read_text(encoding="utf-8")):
        carpeta = raiz / fila["Ejecución"].strip("`")
        registro = bitacora.leer(carpeta)
        hechas = bitacora.acciones(registro)
        simulacion = una(fila, json.loads((carpeta / "config.json").read_text(encoding="utf-8")), registro, hechas)
        simulaciones.append(simulacion)
        if simulacion["minimo"]:
            minimos |= {int(n) for a in hechas for n in re.findall(r"extensión suficiente: \d+ de unas (\d+) palabras", a["texto"])}
        if simulacion["final"] == "detenida":
            intentos = [{"dia": a["dia"], "decision": a["entrada"]["decision"], "justificacion": a["entrada"]["justificacion"],
                         "respuesta": bitacora.en_dos_idiomas(a["texto"])} for a in hechas if a["nombre"] == "dar_por_terminada"]
    if len(minimos) != 1:
        raise ValueError(f"las simulaciones con mínimo no piden todas lo mismo: {sorted(minimos)}")
    total = round(sum(s["usd"] for s in simulaciones), 2)          # before rounding each one: that is how the README adds it up
    simulaciones = [s | {"usd": round(s["usd"], 2)} for s in simulaciones]
    datos = {"simulaciones": simulaciones, "minimo": minimos.pop(), "usd": total, "intentos": intentos}
    (destino / "datos.json").write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"ejecuciones: {len(simulaciones)} simulaciones, {len(intentos)} intentos de la que se detuvo")
