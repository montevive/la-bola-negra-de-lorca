"""Close-up of a character model's face with each mouth shape, in EEVEE: personas/retratos/<clave>-boca-<b>.png.

Usage (from the animatic folder): Blender -b --factory-startup --python-exit-code 1 --python personas/hoja_bocas.py -- <clave>
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import personas  # noqa: E402

BOCAS = ("reposo", "a", "e", "i", "o", "u", "mbp", "f", "cons")
clave = sys.argv[sys.argv.index("--") + 1]
escena = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
col = bpy.data.collections.new("Reparto")
escena.collection.children.link(col)
arm, _ = personas.crear(clave, {"modelo": f"personas/{clave}.blend"}, col, rotulo=False)
bpy.context.view_layer.update()
cabeza = arm.matrix_world @ arm.pose.bones["spine.006"].head
cara = cabeza + Vector((0, -0.02, 0.06))
cam = bpy.data.objects.new("cámara", bpy.data.cameras.new("cámara"))
escena.collection.objects.link(cam)
cam.data.lens, cam.location = 100, cara + Vector((0, -0.9, 0))
cam.rotation_euler = (math.radians(90), 0, 0)
escena.camera = cam
for nombre, energia, giro in (("clave", 4.0, (50, 0, -35)), ("relleno", 1.5, (60, 0, 45))):
    sol = bpy.data.objects.new(nombre, bpy.data.lights.new(nombre, "SUN"))
    sol.data.energy, sol.rotation_euler = energia, tuple(math.radians(g) for g in giro)
    escena.collection.objects.link(sol)
escena.render.engine = "BLENDER_EEVEE"
escena.render.resolution_x = escena.render.resolution_y = 512
formas = [o.data.shape_keys.key_blocks for o in col.objects if o.type == "MESH" and o.data.shape_keys]
salida = Path("personas/retratos")
salida.mkdir(parents=True, exist_ok=True)
for boca in BOCAS:
    for kb in formas:
        for k in kb:
            if k.name.startswith("boca "):
                k.value = 1.0 if k.name == f"boca {boca}" else 0.0
    escena.render.filepath = str((salida / f"{clave}-boca-{boca}.png").resolve())
    bpy.ops.render.render(write_still=True)
print(f"bocas de {clave} en {salida}")
