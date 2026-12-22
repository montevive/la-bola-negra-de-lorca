"""The utensils have their real size and rest at z = 0 (the handheld ones hang from the origin)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "decorados"))

import bpy  # noqa: E402

import doblado  # noqa: E402
import utiles  # noqa: E402

fallos = []


def comprobar(nombre, condicion):
    if not condicion:
        fallos.append(nombre)


def medidas(o):
    bpy.context.view_layer.update()
    p = [o.matrix_world @ v.co for v in o.data.vertices]
    return [max(q[i] for q in p) - min(q[i] for q in p) for i in range(3)], min(q.z for q in p), max(q.z for q in p)


for fabrica, largo in ((utiles.tijeras, (0.14, 0.20)), (utiles.papel_cerrado, (0.10, 0.16)), (utiles.papel_abierto, (0.24, 0.34)),
                       (utiles.azahar, (0.20, 0.32))):
    o = fabrica(f"u {fabrica.__name__}", (0, 0, 0))
    (dx, dy, dz), z0, _ = medidas(o)
    comprobar(f"{fabrica.__name__}: largo {max(dx, dy):.2f} en {largo}", largo[0] <= max(dx, dy) <= largo[1])
    comprobar(f"{fabrica.__name__}: apoya en z = 0 ({z0:.3f})", abs(z0) < 0.006)
bolas = [o for o in bpy.data.objects if o.name.startswith("u papel_abierto")]
comprobar("el papel abierto lleva las bolas", sum(1 for o in bolas for _ in [0]) >= 1 and
          len(bpy.data.objects["u papel_abierto"].data.materials) >= 2)
o = doblado.calcetines_colgando("u colgando", (0, 0, 0))
(_dx, _dy, dz), z0, z1 = medidas(o)
comprobar(f"los calcetines cuelgan del origen ({z1:.3f}, {z0:.3f})", z1 < 0.02 and z0 < -0.20)

if fallos:
    print("FALLOS:\n  " + "\n  ".join(fallos))
    sys.exit(1)
print("útiles correctos")
