"""The floor plan of the ironing room, with the two wide cameras: the one that crossed the line and the one that
replaced it.

Leaves datos.json in the destination, in meters:

    `sala`       [x0, y0, x1, y1], the floor between the walls
    `fijos`      `[{ clase, poligonos }]`, walls and furniture
    `personas`   `{ madre, hermana: { en, estatura } }`, where each one is and how tall, in shot 17 of the animatic
    `camaras`    `{ antes, despues: { ojo, mira, mm }, primeros: [{ ojo, mira, mm }, …] }`, the old wide camera, the
                 new one and the two of the close-ups

The old camera comes from the git history of the sources. If the two do not fall in the frame where the notes
say, it stops.
"""

import ast
import json
import math
import subprocess
from pathlib import Path

ANIMATICA = Path("ejecuciones/20261004-115906-s1929/video/animatica")
DECORADO = ANIMATICA / "decorados/plancha.py"
CAMBIO = "dc5fa30"            # the commit that moved the wide camera
SALA = [-2.25, -2.25, 2.25, 2.25]
PLANO, ALTURA = 17, 1.2       # the shot that was measured, and at what height of each one (meters)
MEDIDO = {"antes": {"madre": 0.26, "hermana": 0.01}, "despues": {"madre": -0.18, "hermana": 0.36}}
CLASES = {"pared": ["pared "], "mesa": ["mesa larga"], "mueble": ["silla ", "taburete", "cubo", "arca", "mesilla"]}
SIN_DIBUJAR = ["manta", "sábana", "pasillo pared"]      # on the table or outside the room


def camaras(codigo: str) -> dict:
    """The calls camara(nombre, mm, ojo, mira) of a set. `mira` can be a variable of the same file."""
    arbol, valores, salen = ast.parse(codigo), {}, {}
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Assign) and isinstance(nodo.targets[0], ast.Tuple) and isinstance(nodo.value, ast.Tuple):
            for nombre, valor in zip(nodo.targets[0].elts, nodo.value.elts):
                try:
                    valores[nombre.id] = ast.literal_eval(valor)
                except (AttributeError, ValueError):
                    pass
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Call) and getattr(nodo.func, "id", "") == "camara":
            nombre, mm, ojo, mira = (valores[a.id] if isinstance(a, ast.Name) else ast.literal_eval(a) for a in nodo.args)
            salen[nombre] = {"ojo": list(ojo), "mira": list(mira), "mm": mm}
    return salen


def en_el_plano(calendario: dict, persona: str) -> list:
    """Where someone is when the shot starts: where their last walk ended or, if they have not walked, where they
    started."""
    inicio = next(p["inicio"] for p in calendario["planos"] if p["n"] == PLANO)
    en = calendario["personajes"][persona]["inicial"]["pos"]
    for a in calendario["acciones"]:
        if a["persona"] == persona and a["verbo"] == "andar" and a["fin"] <= inicio:
            en = a["args"]["ruta"][-1]
    return en


def ancho_en_pantalla(punto: list, camara: dict) -> float:
    """The x in the frame, from −1 to 1, with a 36 mm sensor: the same sum as proyeccion.mjs."""
    f = [m - o for m, o in zip(camara["mira"], camara["ojo"])]
    v = [p - o for p, o in zip(punto, camara["ojo"])]
    avance = sum(a * b for a, b in zip(v, f)) / math.hypot(*f)
    derecha = (v[0] * f[1] - v[1] * f[0]) / math.hypot(f[0], f[1])
    return derecha / avance * camara["mm"] / 18


def generar(fuentes: Path, destino: Path, puertas: dict) -> None:
    r = subprocess.run(["git", "-C", str(fuentes), "show", f"{CAMBIO}^:{DECORADO.as_posix()}"], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"no encuentro la cámara vieja en el historial de las fuentes:\n{r.stderr}")
    vieja, nuevas = camaras(r.stdout), camaras((fuentes / DECORADO).read_text(encoding="utf-8"))
    calendario = json.loads((fuentes / ANIMATICA / "salida/I-3/calendario.json").read_text(encoding="utf-8"))
    decorado = json.loads((fuentes / ANIMATICA / "decorados/plancha.json").read_text(encoding="utf-8"))
    personas = {p.lower(): {"en": en_el_plano(calendario, p), "estatura": calendario["personajes"][p]["estatura"]} for p in ("Madre", "Hermana")}
    generales = {"antes": vieja["general"], "despues": nuevas["general"]}

    sale = {c: {p: round(ancho_en_pantalla([*datos["en"], ALTURA], camara), 2) for p, datos in personas.items()} for c, camara in generales.items()}
    if any(abs(sale[c][p] - x) > 0.0101 for c, personajes in MEDIDO.items() for p, x in personajes.items()):
        raise ValueError(f"en el plano {PLANO} salen {sale}, y las notas dicen {MEDIDO}")
    print(f"plano {PLANO}: {sale}")

    fijos = {c: [o["poligono"] for o in decorado["obstaculos"] if o["nombre"].startswith(tuple(n))] for c, n in CLASES.items()}
    if sum(map(len, fijos.values())) + len(SIN_DIBUJAR) != len(decorado["obstaculos"]):
        raise ValueError("el decorado ha cambiado: hay huellas sin clase")
    datos = {
        "sala": SALA,
        "fijos": [{"clase": c, "poligonos": p} for c, p in fijos.items()],
        "personas": personas,
        "camaras": {**generales, "primeros": [nuevas["madre"], nuevas["hermana"]]},
    }
    (destino / "datos.json").write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
