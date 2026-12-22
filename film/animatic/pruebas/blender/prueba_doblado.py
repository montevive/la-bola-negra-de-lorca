"""Folded garments read as clothing: folded-garment measurements, collar and buttons on top, nothing below the floor."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "decorados"))

import bpy  # noqa: E402

import doblado  # noqa: E402

fallos = []


def comprobar(nombre, condicion):
    if not condicion:
        fallos.append(nombre)


def puntos(o):
    bpy.context.view_layer.update()
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = ev.to_mesh()
    p = [ev.matrix_world @ v.co for v in m.vertices]
    ev.to_mesh_clear()
    return p


def caja(p):
    return [max(q[i] for q in p) - min(q[i] for q in p) for i in range(3)], min(q.z for q in p)


for fabrica, ancho, fondo, alto in ((doblado.camisa_doblada, (0.22, 0.36), (0.20, 0.34), 0.07),
                                    (doblado.sabana_doblada, (0.26, 0.46), (0.26, 0.46), 0.08),
                                    (doblado.bufanda_doblada, (0.25, 0.42), (0.15, 0.24), 0.05),
                                    (doblado.jersey_doblado, (0.24, 0.38), (0.18, 0.32), 0.09)):
    o = fabrica(f"d {fabrica.__name__}", (0, 0, 0))
    (dx, dy, dz), z0 = caja(puntos(o))
    lado_mayor, lado_menor = max(dx, dy), min(dx, dy)
    comprobar(f"{fabrica.__name__}: {dx:.2f} × {dy:.2f} × {dz:.3f}",
              ancho[0] <= lado_mayor <= max(ancho[1], fondo[1]) and min(ancho[0], fondo[0]) <= lado_menor <= fondo[1] and dz <= alto)
    comprobar(f"{fabrica.__name__}: nada bajo el suelo (z mín {z0:.4f})", z0 >= -0.003)
camisa = bpy.data.objects["d camisa_doblada"]
cuerpo_z = sum(q.z for q in puntos(camisa)) / len(puntos(camisa))
for pieza in ("cuello", "botones"):
    hija = next(c for c in camisa.children if c.name.endswith(pieza))
    z = sum(q.z for q in puntos(hija)) / len(puntos(hija))
    comprobar(f"camisa doblada: «{pieza}» arriba (z {z:.3f} frente al cuerpo {cuerpo_z:.3f})", z > cuerpo_z)

if fallos:
    print("FALLOS:\n  " + "\n  ".join(fallos))
    sys.exit(1)
print("doblado correcto")
