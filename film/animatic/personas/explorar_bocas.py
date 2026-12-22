"""What each axis of each facial bone of a character model does: opening, width and height of the lower lip at ±10°.
Used to set the signs in bocas.FORMAS.
Usage: Blender -b --factory-startup --python personas/explorar_bocas.py -- madre"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import bpy  # noqa: E402

import personas  # noqa: E402

clave = sys.argv[sys.argv.index("--") + 1]
col = bpy.data.collections.new("E")
bpy.context.scene.collection.children.link(col)
arm, _ = personas.crear("E", {"modelo": f"personas/{clave}.blend"}, col, rotulo=False)
cuerpo = next(o for o in col.objects if o.type == "MESH" and "lip.T.L" in o.vertex_groups)
for m in cuerpo.modifiers:
    if m.type == "MASK":
        m.show_viewport = False                     # same vertex indices in the evaluated mesh
grupos = lambda p: {g.index for g in cuerpo.vertex_groups if g.name.startswith(p)}   # noqa: E731
sup = [v.index for v in cuerpo.data.vertices if any(e.group in grupos("lip.T") and e.weight > 0.5 for e in v.groups)]
inf = [v.index for v in cuerpo.data.vertices if any(e.group in grupos("lip.B") and e.weight > 0.5 for e in v.groups)]


def medir():
    bpy.context.view_layer.update()
    ev = cuerpo.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices
    s, i = [ev[k].co for k in sup], [ev[k].co for k in inf]
    zc = lambda pts: sum(p.z for p in ([p for p in pts if abs(p.x) < 0.008] or pts)) / len([p for p in pts if abs(p.x) < 0.008] or pts)  # noqa: E731
    return zc(s) - zc(i), max(p.x for p in s + i) - min(p.x for p in s + i), sum(p.z for p in i) / len(i)


base = medir()
for hueso in ("jaw_master", "lip.T.L", "lip.T.L.001", "lip.B.L", "lip.B.L.001", "chin", "cheek.B.L"):
    pb = arm.pose.bones[hueso]
    pb.rotation_mode = "XYZ"
    for eje in range(3):
        for signo in (1, -1):
            pb.rotation_euler = (0, 0, 0)
            pb.rotation_euler[eje] = math.radians(10 * signo)
            d = [round((x - y) * 1000, 1) for x, y in zip(medir(), base)]
            print(f"EJE {hueso:12} {'XYZ'[eje]}{'+' if signo > 0 else '-'}  abertura {d[0]:+6.1f} mm  ancho {d[1]:+6.1f} mm  labio inf {d[2]:+6.1f} mm")
    pb.rotation_euler = (0, 0, 0)
