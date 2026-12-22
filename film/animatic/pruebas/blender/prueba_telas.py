"""The simulated cloths hang downward from their grip point and end up as a fixed mesh."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "decorados"))

import bpy  # noqa: E402

import telas  # noqa: E402

fallos = []


def comprobar(nombre, condicion):
    if not condicion:
        fallos.append(nombre)


def puntos(o):
    bpy.context.view_layer.update()
    return [o.matrix_world @ v.co for v in o.data.vertices]


for fabrica, cuelga in ((telas.camisa_colgando, 0.45), (telas.camisa_entre_manos, 0.25), (telas.bufanda_colgando, 0.40)):
    o = fabrica(f"t {fabrica.__name__}", )
    p = puntos(o)
    comprobar(f"{fabrica.__name__}: sin modificador de tela", not any(m.type == "CLOTH" for m in o.modifiers))
    comprobar(f"{fabrica.__name__}: el agarre está en el origen (z máx {max(q.z for q in p):.3f})", max(q.z for q in p) < 0.03)
    comprobar(f"{fabrica.__name__}: cuelga al menos {cuelga} m ({-min(q.z for q in p):.2f})", -min(q.z for q in p) >= cuelga)
colgando = bpy.data.objects["t camisa_colgando"]
puntas = [q for q in puntos(colgando) if abs(q.x) > 0.30]           # what is left of the sleeves, away from the center
comprobar(f"las mangas caen (la más alta, a z {max(q.z for q in puntas):.2f})" if puntas else "las mangas caen",
          not puntas or max(q.z for q in puntas) < -0.15)
comprobar("la camisa colgando no es plana", max(abs(q.y) for q in puntos(colgando)) > 0.02)
regazo = telas.camisa_en_regazo("t regazo")
p = puntos(regazo)
comprobar("en el regazo queda casi plana (< 15 cm de alto)", max(q.z for q in p) - min(q.z for q in p) < 0.15)
comprobar(f"en el regazo descansa bajo las manos (z mín {min(q.z for q in p):.3f})", -0.05 <= min(q.z for q in p) <= -0.02)
comprobar("con la cinta y la aguja", any(c.name.startswith("t regazo cinta") for c in regazo.children)
          and any(c.name.startswith("t regazo aguja") for c in regazo.children))

if fallos:
    print("FALLOS:\n  " + "\n  ".join(fallos))
    sys.exit(1)
print("telas correctas")
