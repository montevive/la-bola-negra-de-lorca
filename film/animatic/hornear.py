"""Bakes an animatic for the web: the set and its pieces go into a GLB with no animation, and the position of every piece
that moves, frame by frame, into a compact binary. It runs inside Blender and does not save the .blend.

Usage: Blender -b <cuadro>.blend --python-exit-code 1 --python hornear.py -- <output folder> [step]
"""
import json
import sys
from array import array
from pathlib import Path

import bpy
from mathutils import Matrix

args = sys.argv[sys.argv.index("--") + 1:]
salida, paso = Path(args[0]), int(args[1]) if len(args) > 1 else 2
esc = bpy.context.scene
fotogramas = list(range(esc.frame_start, esc.frame_end + 1, paso))
mallas = [o for o in esc.objects if o.type == "MESH"]


def oculta(o) -> bool:
    return o.hide_render or any(c.hide_render for c in o.users_collection)


# 1. Tracks: position (mm), quaternion (×32767) and visibility of each mesh
pistas = {o.name: [] for o in mallas}
escalas = {}
for f in fotogramas:
    esc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    for o in mallas:
        e = o.evaluated_get(dg)
        p, q, s = e.matrix_world.decompose()
        previo = pistas[o.name][-1] if pistas[o.name] else None
        if previo and sum(a * b for a, b in zip(previo[3:7], q)) < 0:
            q.negate()
        pistas[o.name].append([round(v * 1000) for v in p] + [round(v * 32767) for v in q] + [0 if oculta(o) or max(s) < 0.01 else 1])   # whoever is off stage is scaled down to almost zero
        escalas.setdefault(o.name, []).append(tuple(round(v, 4) for v in s))
moviles = [n for n, filas in pistas.items() if any(max(abs(a - b) for a, b in zip(filas[0][:3], g[:3])) > 1
           or max(abs(a - b) for a, b in zip(filas[0][3:7], g[3:7])) > 20 or g[7] != filas[0][7] for g in filas)]
ocultas = [n for n, filas in pistas.items() if n not in moviles and not filas[0][7]]
for n in moviles:
    vistas = {e for e, fila in zip(escalas[n], pistas[n]) if fila[7]}
    if any(max(abs(a - b) for a, b in zip(e, g)) > 0.002 for e in vistas for g in vistas):
        print("@aviso escala variable", n, sorted(vistas)[:3])

# by columns and as differences: still stretches become zeros and gzip removes them
datos = array("h")
for n in moviles:
    for c in range(7):
        previo = 0
        for fila in pistas[n]:
            d = fila[c] - previo
            datos.append((d + 32768) % 65536 - 32768)
            previo = fila[c]
visibles = {n: [[i, fila[7]] for i, fila in enumerate(pistas[n]) if i == 0 or fila[7] != pistas[n][i - 1][7]] for n in moviles}

# 2. Evaluated geometry, with no parents, armatures or modifiers
esc.frame_set(esc.frame_start)
dg = bpy.context.evaluated_depsgraph_get()
camaras = {o.name: {"mm": round(o.data.lens, 2), "m": [round(v, 5) for fila in o.matrix_world for v in fila]}
           for o in esc.objects if o.type == "CAMERA"}
luces = [{"tipo": o.data.type, "energia": o.data.energy, "m": [round(v, 5) for fila in o.matrix_world for v in fila]}
         for o in esc.objects if o.type == "LIGHT" and not oculta(o)]
nuevos = []
for o in mallas:
    if o.name in ocultas:
        continue
    e = o.evaluated_get(dg)
    malla = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=dg)
    nuevos.append((o.name, malla, e.matrix_world.copy()))
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
for nombre, malla, m in nuevos:
    o = bpy.data.objects.new(nombre, malla)
    o.matrix_world = m
    o["n"] = nombre                 # three.js cleans up node names; this one travels untouched in userData
    esc.collection.objects.link(o)
salida.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(salida / "escena.glb"), export_format="GLB", export_animations=False,
                          export_cameras=False, export_lights=False, export_extras=True, export_yup=False)
(salida / "pistas.bin").write_bytes(datos.tobytes())
(salida / "pistas.json").write_text(json.dumps({"fps": esc.render.fps / paso, "n": len(fotogramas), "moviles": moviles,
    "visibles": visibles,
    "escalas": {n: next((e for e, fila in zip(escalas[n], pistas[n]) if fila[7]), (1, 1, 1)) for n in moviles}, "camaras": camaras, "luces": luces}, ensure_ascii=False, separators=(",", ":")))
print("@listo", len(fotogramas), "muestras;", len(mallas), "mallas;", len(moviles), "se mueven;", "ocultas", ocultas)
