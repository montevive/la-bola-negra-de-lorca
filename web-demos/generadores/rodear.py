"""The floor plan of the study: what the browser needs to move its furniture and look for the path around it.

Leaves datos.json in the destination, in meters:

    `sala`       [x0, y0, x1, y1], the floor between the walls
    `fijos`      `[{ clase, poligonos }]`, the footprints that do not move: walls, window, wall map and bookcase
    `muebles`    `{ id: { en, poligonos } }`, the furniture that moves: where its center is and its footprints around it
    `pelicula`   `{ de, a, ruta }`, the walk of the Father from his armchair to the barometer, as it came out in the animatic
    `puerta`     the point where people come in
    `recorridos` `{ todos, rodeos }`, those of the whole play: it is the figure in the text of the card
"""

import json
from pathlib import Path

ANIMATICA = Path("ejecuciones/20261004-115906-s1929/video/animatica")
SALA = [-2.5, -2.5, 2.5, 2.5]
CUADROS = ["I-1", "I-2", "I-3", "II", "III-1", "III-2", "III-3"]
# Each piece of furniture moves with all its footprints: the desk, with its drawers and what is on it. The chair
# goes apart.
MUEBLES = {
    "mesa": ["mesa despacho", "cajonera", "cajonera.001", "carpeta de cuero", "tintero"],
    "butaca": ["butaca"],
    "silla": ["silla asiento", "silla respaldo", "silla pata 0", "silla pata 1", "silla pata 2", "silla pata 3"],
}
FIJOS = {
    "pared": ["pared "],
    "ventana": ["persiana "],
    "plano": ["plano de fincas", "marco del plano", "finca "],
    "estanteria": ["estantería", "fila de libros "],
}


def sin_repetir(poligonos: list) -> list:
    """The seven slats of the blind, or the three rows of books, give the same footprint: one is enough."""
    return [p for i, p in enumerate(poligonos) if p not in poligonos[:i]]


def repartir(obstaculos: list) -> tuple[dict, dict]:
    """The footprints of the set, by class (the fixed ones) and by piece of furniture. Each one has to have a place,
    and only one."""
    fijos = {c: [o["poligono"] for o in obstaculos if o["nombre"].startswith(tuple(n))] for c, n in FIJOS.items()}
    muebles = {m: [o["poligono"] for o in obstaculos if o["nombre"] in n] for m, n in MUEBLES.items()}
    colocadas = sum(map(len, [*fijos.values(), *muebles.values()]))
    if colocadas != len(obstaculos) or not all([*fijos.values(), *muebles.values()]):
        raise ValueError(f"el decorado ha cambiado: {len(obstaculos)} huellas y {colocadas} con sitio")
    return ({c: sin_repetir(p) for c, p in fijos.items()}, {m: sin_repetir(p) for m, p in muebles.items()})


def centro(poligonos: list) -> list:
    xs, ys = zip(*(p for poligono in poligonos for p in poligono))
    return [round((min(xs) + max(xs)) / 2, 4), round((min(ys) + max(ys)) / 2, 4)]


def alrededor(poligonos: list) -> dict:
    x, y = centro(poligonos)
    return {"en": [x, y], "poligonos": [[[round(u - x, 4), round(v - y, 4)] for u, v in p] for p in poligonos]}


def recorridos(animatica: Path) -> dict:
    """How many times someone walks in the play, and in how many they turn a corner on the way."""
    acciones = [a for c in CUADROS for a in json.loads((animatica / f"salida/{c}/calendario.json").read_text(encoding="utf-8"))["acciones"]]
    # calendario.py makes each exit one meter longer, past the door: that last point is not a detour.
    rutas = [a["args"]["ruta"][:-1] if a["verbo"] == "salir" else a["args"]["ruta"] for a in acciones if "ruta" in a["args"]]
    return {"todos": len(rutas), "rodeos": sum(len(r) > 2 for r in rutas)}


def generar(fuentes: Path, destino: Path, puertas: dict) -> None:
    despacho = json.loads((fuentes / ANIMATICA / "decorados/despacho.json").read_text(encoding="utf-8"))
    fijos, muebles = repartir(despacho["obstaculos"])
    calendario = json.loads((fuentes / ANIMATICA / "salida/I-2/calendario.json").read_text(encoding="utf-8"))
    ruta = next(a["args"]["ruta"] for a in calendario["acciones"]
                if a["persona"] == "Padre" and a["verbo"] == "andar" and a["nombres"].get("marca") == "barometro")
    datos = {
        "sala": SALA,
        "fijos": [{"clase": c, "poligonos": p} for c, p in fijos.items()],
        "muebles": {m: alrededor(p) for m, p in muebles.items()},
        "pelicula": {"de": ruta[0], "a": ruta[-1], "ruta": ruta},
        "puerta": despacho["marcas"]["puerta"]["pos"][:2],
        "recorridos": recorridos(fuentes / ANIMATICA),
    }
    (destino / "datos.json").write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
