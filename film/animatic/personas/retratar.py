"""Front, three-quarter and profile portraits of a character model, in EEVEE, to compare with the character sheet.

Usage (from the animatic folder): Blender -b --factory-startup --python-exit-code 1 --python personas/retratar.py -- <clave>
Writes personas/retratos/<clave>-{frente,tres-cuartos,perfil}.png
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import bpy  # noqa: E402

import personas  # noqa: E402

clave = sys.argv[sys.argv.index("--") + 1]
escena = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
coleccion = bpy.data.collections.new("Reparto")
escena.collection.children.link(coleccion)
arm, _ = personas.crear(clave, {"modelo": f"personas/{clave}.blend"}, coleccion, rotulo=False)
cam = bpy.data.objects.new("cámara", bpy.data.cameras.new("cámara"))
escena.collection.objects.link(cam)
cam.data.lens, cam.location, cam.rotation_euler = 50, (0, -5.2, 1.05), (math.radians(90), 0, 0)
escena.camera = cam
for nombre, energia, giro in (("clave", 4.0, (50, 0, -35)), ("relleno", 1.5, (60, 0, 45))):
    sol = bpy.data.objects.new(nombre, bpy.data.lights.new(nombre, "SUN"))
    sol.data.energy, sol.rotation_euler = energia, tuple(math.radians(g) for g in giro)
    escena.collection.objects.link(sol)
escena.render.engine = "BLENDER_EEVEE"
escena.render.resolution_x, escena.render.resolution_y = 768, 1024
salida = Path("personas/retratos")
salida.mkdir(parents=True, exist_ok=True)
for vista, angulo in (("frente", 0), ("tres-cuartos", -35), ("perfil", -90)):
    arm.rotation_euler = (0, 0, math.radians(angulo))
    escena.render.filepath = str((salida / f"{clave}-{vista}.png").resolve())
    bpy.ops.render.render(write_still=True)
print(f"retratos de {clave} en {salida}")
