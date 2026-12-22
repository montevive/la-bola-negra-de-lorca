"""The fabric patterns have real measurements, a grip group and their parts attached to the cloth with Surface Deform."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "decorados"))

import bpy  # noqa: E402

import patrones  # noqa: E402

fallos = []


def comprobar(nombre, condicion):
    if not condicion:
        fallos.append(nombre)


def medidas(o):
    p = [v.co for v in o.data.vertices]
    return [max(q[i] for q in p) - min(q[i] for q in p) for i in range(3)]


for fabrica, (ancho, alto), piezas in ((patrones.camisa, ((1.6, 1.8), (0.74, 0.82)), ("cuello", "tapeta", "botones")),
                                       (patrones.bufanda, ((1.38, 1.42), (0.19, 0.31)), ("flecos",)),
                                       (patrones.sabana, ((2.35, 2.45), (1.55, 1.65)), ("monograma",)),
                                       (patrones.jersey, ((1.4, 1.75), (0.62, 0.75)), ("cuello",)),
                                       (patrones.calcetin, ((0.08, 0.18), (0.20, 0.42)), ())):
    o = fabrica(f"p {fabrica.__name__}")
    dx, dy, dz = medidas(o)
    comprobar(f"{fabrica.__name__}: {dx:.2f} × {dy:.2f} (esperado {ancho} × {alto})",
              ancho[0] <= dx <= ancho[1] and alto[0] <= dy <= alto[1])
    agarre = o.vertex_groups.get("agarre")
    comprobar(f"{fabrica.__name__}: grupo de agarre con vértices",
              agarre is not None and any(agarre.index in [g.group for g in v.groups] for v in o.data.vertices))
    for pieza in piezas:
        hija = next((c for c in o.children if c.name.endswith(pieza)), None)
        sd = hija and next((m for m in hija.modifiers if m.type == "SURFACE_DEFORM"), None)
        comprobar(f"{fabrica.__name__}: «{pieza}» pegada a la tela (Surface Deform enlazado)", bool(sd) and sd.is_bound)
    comprobar(f"{fabrica.__name__}: con material de tela", bool(o.data.materials) and o.data.materials[0] is not None)

if fallos:
    print("FALLOS:\n  " + "\n  ".join(fallos))
    sys.exit(1)
print("patrones correctos")
