"""Close-up of every object and garment of the ironing room (EEVEE, studio light): salida/revision/objetos/<nombre>.png.
Usage (from the animatic folder): Blender -b decorados/plancha.blend --python-exit-code 1 --python personas/hoja_objetos.py"""

import math
from pathlib import Path

import bpy
from mathutils import Vector

NOMBRES = ["camisa", "camisa (mano)", "calcetines", "calcetines (mano)", "bufanda", "bufanda (mano)", "bolas",
           "bolas (dejado)", "tijeras", "azahar", "camisa doblándose", "camisa cosiéndose", "sábanas arca 5",
           "jersey cuello alto", "maleta", "maleta tapa cerrada"]
escena = bpy.context.scene
estudio = bpy.data.collections.new("Estudio")
escena.collection.children.link(estudio)
cam = bpy.data.objects.new("cámara estudio", bpy.data.cameras.new("cámara estudio"))
estudio.objects.link(cam)
sol = bpy.data.objects.new("sol estudio", bpy.data.lights.new("sol estudio", "SUN"))
sol.data.energy, sol.rotation_euler = 3.0, (math.radians(50), 0, math.radians(-30))
estudio.objects.link(sol)
escena.camera, escena.render.engine = cam, "BLENDER_EEVEE"
escena.render.resolution_x = escena.render.resolution_y = 512
salida = Path("salida/revision/objetos")
salida.mkdir(parents=True, exist_ok=True)
todos = [o for o in escena.objects if o.type == "MESH"]
for nombre in NOMBRES:
    o = bpy.data.objects.get(nombre)
    if o is None:
        print("falta", nombre)
        continue
    grupo = [o, *o.children_recursive]
    for x in todos:
        x.hide_render = x not in grupo
    bpy.context.view_layer.update()
    puntos = [p.matrix_world @ Vector(c) for p in grupo for c in p.bound_box]
    centro = sum(puntos, Vector()) / len(puntos)
    radio = max((p - centro).length for p in puntos)
    cam.location = centro + Vector((0.6, -1.0, 0.8)).normalized() * radio * 3.2
    cam.rotation_euler = (centro - cam.location).to_track_quat("-Z", "Y").to_euler()
    escena.render.filepath = str((salida / f"{nombre}.png").resolve())
    bpy.ops.render.render(write_still=True)
print("objetos en", salida)
