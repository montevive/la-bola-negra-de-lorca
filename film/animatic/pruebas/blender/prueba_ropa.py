"""The small clothing items have real measurements and fabric textures; fabrics are dyed over gray; the piles stack."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "decorados"))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import doblado  # noqa: E402
import ropa  # noqa: E402

fallos = []


def comprobar(nombre, condicion):
    if not condicion:
        fallos.append(nombre)


def caja(o):
    bpy.context.view_layer.update()
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    puntos = [ev.matrix_world @ Vector(c) for c in ev.bound_box]
    return [max(p[i] for p in puntos) - min(p[i] for p in puntos) for i in range(3)], min(p.z for p in puntos), max(p.z for p in puntos)


for fabrica, medidas in ((ropa.panuelo, (0.20, 0.20)), (ropa.calzoncillos, (0.24, 0.18))):
    o = fabrica(f"p {fabrica.__name__}", (0, 0, 0))
    (dx, dy, dz), z0, _ = caja(o)
    comprobar(f"{fabrica.__name__}: {dx:.2f} × {dy:.2f} (esperado ~{medidas})",
              abs(dx - medidas[0]) < 0.04 and abs(dy - medidas[1]) < 0.04 and dz < 0.12)
    comprobar(f"{fabrica.__name__}: apoya en z = 0 ({z0:.3f})", abs(z0) < 0.006)
    texturas = [n for m in o.data.materials if m and m.node_tree for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image]
    comprobar(f"{fabrica.__name__}: tiene textura de tela", bool(texturas))
camisa = doblado.camisa_doblada("p camisa", (0, 0, 0), relajar=False)
tela = next(m for m in camisa.data.materials if m and m.name.startswith("tela stretch_poplin"))
gris = [n for n in tela.node_tree.nodes if n.type == "HUE_SAT"]
comprobar("la textura se pasa a gris antes de teñirla (si no, la camisa sale del color de la popelina)",
          bool(gris) and gris[0].inputs["Saturation"].default_value == 0.0)
pila = ropa.monton("pila", doblado.camisa_doblada, 4, (1.0, 0.0, 0.0), semilla=3)
alturas = sorted(caja(o)[1] for o in pila)
comprobar(f"el montón apila hacia arriba ({[round(a, 3) for a in alturas]})", all(b > a + 0.015 for a, b in zip(alturas, alturas[1:])))
giros = {round(o.rotation_euler.z, 3) for o in pila} | {tuple(round(c, 3) for c in o.data.vertices[0].co) for o in pila}
comprobar("el montón no repite exactamente la misma posición (cada prenda, un poco girada)", len(giros) > 2)

if fallos:
    print("FALLOS:\n  " + "\n  ".join(fallos))
    sys.exit(1)
print("ropa correcta")
