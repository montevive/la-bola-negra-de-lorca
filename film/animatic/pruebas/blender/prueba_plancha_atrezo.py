"""The ironing room has its five prop states, the variants and the garments, and nothing clips through or floats."""

import sys
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree

bpy.ops.wm.open_mainfile(filepath=str(Path(__file__).resolve().parents[2] / "decorados" / "plancha.blend"))
fallos = []


def comprobar(nombre, condicion):
    if not condicion:
        fallos.append(nombre)


ESTADOS = ["maleta-poca", "maleta-media", "maleta-llena", "maleta-tapada", "maleta-cerrada"]
raiz = bpy.data.collections.get("Atrezo")
comprobar("estados de atrezo", raiz is not None and [c.name for c in raiz.children] == ESTADOS)
for nombre in ("camisa (mano)", "calcetines (mano)", "bufanda (mano)", "bolas (mano)", "bolas (dejado)"):
    o = bpy.data.objects.get(nombre)
    comprobar(f"variante «{nombre}», hija de su objeto", o is not None and o.parent is not None
              and o.parent.name == nombre.split(" (")[0])
for nombre in ("camisa doblándose", "camisa cosiéndose"):
    o = bpy.data.objects.get(nombre)
    comprobar(f"prenda «{nombre}» en «Prendas», oculta", o is not None and o.hide_render
              and "Prendas" in [c.name for c in o.users_collection])


def arbol(o):
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    malla = ev.to_mesh()
    t = BVHTree.FromPolygons([ev.matrix_world @ v.co for v in malla.vertices], [list(f.vertices) for f in malla.polygons])
    ev.to_mesh_clear()
    return t


def puntos_ev(o):
    """World-space vertices of the evaluated mesh (Surface Deform parts already where their cloth carries them)."""
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    malla = ev.to_mesh()
    p = [ev.matrix_world @ v.co for v in malla.vertices]
    ev.to_mesh_clear()
    return p


bpy.context.view_layer.update()
fijos = [bpy.data.objects[n] for n in ("mesa larga", "manta", "maleta", "arca", "silla 0", "silla 1", "taburete")
         if n in bpy.data.objects]
arboles = {o.name: arbol(o) for o in fijos}
if raiz:
    for estado in raiz.children:
        for o in [o for o in estado.all_objects if o.type == "MESH" and not o.name.startswith(("maleta tapa", "maleta correas"))]:
            t = arbol(o)
            for nombre, f in arboles.items():
                if t.overlap(f):
                    comprobar(f"{estado.name}: «{o.name}» atraviesa «{nombre}»", False)

# Objects resting in the suitcase or the chest do not float: there is a pile less than 3 cm below them
for objeto, estado in (("bufanda", "maleta-llena"), ("calcetines", "maleta-poca"), ("bolas", "maleta-poca")):
    o = bpy.data.objects.get(objeto)
    if o is None or raiz is None:
        continue
    candidatos = list(raiz.children[estado].all_objects) + [bpy.data.objects[n] for n in ("bufanda", "bolas", "calcetines")
                                                            if n in bpy.data.objects and n != objeto]
    debajo = [p for p in candidatos if p.type == "MESH" and abs(p.location.x - o.location.x) < 0.25
              and abs(p.location.y - o.location.y) < 0.25]       # the clothes in the chest or whatever is on top of it (the scarf)
    base = min((o.matrix_world @ v.co).z for v in o.data.vertices)
    debajo = [p for p in debajo if min((p.matrix_world @ v.co).z for v in p.data.vertices) < base - 0.005]   # only what is below
    tope = max((max((p.matrix_world @ v.co).z for v in p.data.vertices) for p in debajo), default=0.0)
    comprobar(f"«{objeto}» descansa sobre la ropa en {estado} (hueco {base - tope:.3f} m)", -0.01 <= base - tope <= 0.03)

# The objects in the chest do not intersect one another
arca = [bpy.data.objects[n] for n in ("bufanda", "calcetines", "bolas") if n in bpy.data.objects]
for i, x in enumerate(arca):
    for y in arca[i + 1:]:
        comprobar(f"en el arca, «{x.name}» y «{y.name}» no se atraviesan", not arbol(x).overlap(arbol(y)))

# Each object, where the shot list leaves it: no sinking or floating, no clipping the table, piles or other objects put down
MESA, ENCIMA = (0.80, 0.80, 0.83), (0.85, -1.07, 0.82)
dejados = (("camisa", MESA), ("calcetines", MESA), ("tijeras", MESA), ("bolas", MESA), ("bufanda", ENCIMA), ("azahar", ENCIMA))
superficie = [bpy.data.objects[n] for n in ("sábana", "manta", "maleta") if n in bpy.data.objects]
if raiz:
    superficie += [o for o in raiz.children["maleta-llena"].all_objects if o.type == "MESH"
                   and not o.name.startswith(("maleta tapa", "maleta correas"))]
colocados = []
for nombre, marca in dejados:
    principal = bpy.data.objects.get(nombre)
    variante = bpy.data.objects.get(f"{nombre} (dejado)")
    comprobar(f"«{nombre}» tiene forma «dejado»", variante is not None)
    if principal is None or variante is None:
        continue
    principal.location = marca
    bpy.context.view_layer.update()
    t_var = arbol(variante)
    for s in superficie:
        comprobar(f"«{nombre}» dejado no atraviesa «{s.name}»", not t_var.overlap(arbol(s)))
    for otro in colocados:
        comprobar(f"«{nombre}» y «{otro.name}» dejados no se atraviesan", not t_var.overlap(arbol(otro)))
    puntos = puntos_ev(variante)                       # the highest point of what lies under its footprint (collars included)
    x0, x1, y0, y1 = min(q.x for q in puntos), max(q.x for q in puntos), min(q.y for q in puntos), max(q.y for q in puntos)
    base = min(q.z for q in puntos)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    tope_s = 0.0
    for o in superficie:               # a surface with few vertices (the sheet is a box) counts if it covers the center
        q = puntos_ev(o)
        if min(v.x for v in q) <= cx <= max(v.x for v in q) and min(v.y for v in q) <= cy <= max(v.y for v in q):
            tope_s = max([tope_s] + [v.z for v in q if v.z < base + 0.005])
        tope_s = max([tope_s] + [v.z for v in q if x0 <= v.x <= x1 and y0 <= v.y <= y1 and v.z < base + 0.005])
    hueco = base - tope_s
    comprobar(f"«{nombre}» dejado descansa (hueco {hueco:.3f} m)", -0.003 <= hueco <= 0.03)
    colocados.append(variante)

if fallos:
    print("FALLOS:\n  " + "\n  ".join(fallos))
    sys.exit(1)
print("plancha con atrezo correcta")
