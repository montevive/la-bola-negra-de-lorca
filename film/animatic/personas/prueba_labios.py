"""Front close-up of a character model saying a real line, with its audio: to judge lip sync outside the staging (in I.3
many mouths are not visible: bowed heads, profiles).

Usage (from the animatic folder): Blender -b --factory-startup --python-exit-code 1 --python personas/prueba_labios.py -- \\
        <clave> <voces/x.mp3> <recorte> <duracion> "<texto>" <salida.mp4>
"""

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import labios  # noqa: E402
import personas  # noqa: E402
from construir import animar_labios  # noqa: E402

clave, audio, recorte, duracion, texto, salida = sys.argv[sys.argv.index("--") + 1:]
recorte, duracion = float(recorte), float(duracion)
oidas = [tuple(x) for x in json.loads((AQUI / "voces" / "labios" / f"{Path(audio).stem}.json").read_text(encoding="utf-8"))]
n = round(duracion * labios.FPS) + 12
pista, aviso = labios.pista_voz(texto, oidas, labios.energia(AQUI / audio), recorte, duracion, 0.0, n)
pesos = labios.cerrar(pista)
escena = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
col = bpy.data.collections.new("Reparto")
escena.collection.children.link(col)
arm, _ = personas.crear(clave, {"modelo": f"personas/{clave}.blend"}, col, rotulo=False)
animar_labios(clave, pesos, col)
bpy.context.view_layer.update()
cara = arm.matrix_world @ arm.pose.bones["spine.006"].head + Vector((0, -0.02, 0.05))
cam = bpy.data.objects.new("cámara", bpy.data.cameras.new("cámara"))
escena.collection.objects.link(cam)
cam.data.lens, cam.location, cam.rotation_euler = 85, cara + Vector((0, -1.0, 0)), (math.radians(90), 0, 0)
escena.camera = cam
for nombre, energia, giro in (("clave", 4.0, (50, 0, -35)), ("relleno", 1.5, (60, 0, 45))):
    sol = bpy.data.objects.new(nombre, bpy.data.lights.new(nombre, "SUN"))
    sol.data.energy, sol.rotation_euler = energia, tuple(math.radians(g) for g in giro)
    escena.collection.objects.link(sol)
escena.render.engine = "BLENDER_EEVEE"
escena.render.resolution_x, escena.render.resolution_y = 640, 640
escena.render.fps, escena.frame_start, escena.frame_end = labios.FPS, 1, n
with tempfile.TemporaryDirectory() as tmp:
    escena.render.filepath = f"{tmp}/#####"
    bpy.ops.render.render(animation=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(labios.FPS), "-i", f"{tmp}/%05d.png",
                    "-ss", str(recorte), "-t", str(duracion), "-i", str(AQUI / audio), "-c:v", "libx264", "-pix_fmt",
                    "yuv420p", "-c:a", "aac", "-shortest", salida], check=True)
print(f"{salida}: {texto}{' (aviso: Whisper no casa)' if aviso else ''}")
