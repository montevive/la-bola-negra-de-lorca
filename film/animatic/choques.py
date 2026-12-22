"""Collisions between characters: the stretches where two visible people are too close (centers less than
`umbral` meters apart), with their shot, to warn before rendering."""

import itertools
import math

import movimiento


def cercanos(cal: dict, umbral: float = 0.45, paso: float = 0.125) -> list:
    personas, abiertos, salida = list(cal["personajes"]), {}, []
    for i in range(int(cal["duracion"] / paso) + 1):
        t = i * paso
        rz = {p: movimiento.raiz(cal, p, t) for p in personas}
        for a, b in itertools.combinations(personas, 2):
            juntos = rz[a]["visible"] and rz[b]["visible"]
            d = math.dist(rz[a]["pos"][:2], rz[b]["pos"][:2]) if juntos else math.inf
            if d < umbral:
                e = abiertos.setdefault((a, b), {"a": a, "b": b, "inicio": t, "fin": t, "minimo": d})
                e["fin"], e["minimo"] = t, min(e["minimo"], d)
            elif (a, b) in abiertos:
                salida.append(abiertos.pop((a, b)))
    salida += abiertos.values()
    for e in salida:
        e["plano"] = next((p["n"] for p in cal["planos"] if p["inicio"] <= e["inicio"] < p["fin"]), cal["planos"][-1]["n"])
        e["inicio"], e["fin"], e["minimo"] = round(e["inicio"], 2), round(e["fin"], 2), round(e["minimo"], 2)
    return sorted(salida, key=lambda e: e["inicio"])
