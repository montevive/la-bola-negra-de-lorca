"""A minimal set for the tests: floor, four marks, a camera, a letter, a light and a table.

As a script: Blender -b --factory-startup --python decorado_prueba.py -- <salida.blend>  (saves and exports it)
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def crear() -> None:
    escena = bpy.context.scene
    for o in list(escena.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    cols = {}
    for nombre in ("Marcas", "Cámaras", "Objetos", "Luces"):
        cols[nombre] = bpy.data.collections.new(nombre)
        escena.collection.children.link(cols[nombre])
    tarde = bpy.data.collections.new("tarde")
    cols["Luces"].children.link(tarde)
    sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
    sol.rotation_euler = (math.radians(50), 0, math.radians(30))
    tarde.objects.link(sol)
    suelo = bpy.data.objects.new("suelo", bpy.data.meshes.new("suelo"))
    suelo.data.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)])
    escena.collection.objects.link(suelo)

    def marca(nombre, pos, angulo, **props):
        o = bpy.data.objects.new(nombre, None)
        o.location, o.rotation_euler, o.empty_display_type = pos, (0, 0, angulo), "ARROWS"
        for k, v in props.items():
            o[k] = v
        cols["Marcas"].objects.link(o)

    marca("butaca", (0, 1, 0), 0.0, asiento=0.48)
    marca("ante-mesa", (0, -1, 0), math.pi)
    marca("puerta", (-2, -2, 0), math.pi, puerta=True)
    marca("mesa", (0, 0.5, 0.78), 0.0)
    cam = bpy.data.objects.new("general", bpy.data.cameras.new("general"))
    cam.location = (4, -4, 2.5)
    cam.rotation_euler = (Vector((0, 0, 1)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cols["Cámaras"].objects.link(cam)
    carta = bpy.data.objects.new("carta", bpy.data.meshes.new("carta"))
    carta.data.from_pydata([(-0.11, -0.06, 0), (0.11, -0.06, 0), (0.11, 0.06, 0), (-0.11, 0.06, 0)], [], [(0, 1, 2, 3)])
    carta.location = (0, 0.5, 0.79)
    cols["Objetos"].objects.link(carta)
    escena.camera = cam

    def caja(nombre, x0, y0, z0, x1, y1, z1, coleccion=escena.collection):
        o = bpy.data.objects.new(nombre, bpy.data.meshes.new(nombre))
        v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        o.data.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        coleccion.objects.link(o)
        return o

    # Obstacles: a table rotated 30° (counts); ceiling, door leaf, a box in a hidden collection, a platform
    # and a hill (do not count)
    mesa = caja("mesa camilla", -0.5, -0.3, 0.0, 0.5, 0.3, 0.75)
    mesa.location, mesa.rotation_euler = (1.5, 0.0, 0.0), (0, 0, math.radians(30))
    caja("techo", -3, -3, 2.5, 3, 3, 2.6)
    caja("hoja de la puerta", -2.5, -2.1, 0, -2.4, -1.9, 2.1)
    previz = bpy.data.collections.new("previz")
    escena.collection.children.link(previz)
    previz.hide_render = True
    caja("plano viejo", 1, 1, 0, 2, 2, 1, previz)
    caja("tarima", -3, 2, 0, 3, 3, 0.1)                     # walked on
    caja("monte", -20, 10, 0.3, 20, 30, 12)                 # terrain: footprint over 200 m²


if __name__ == "__main__" and "--" in sys.argv:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    import exportar_decorado

    salida = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    crear()
    bpy.ops.wm.save_as_mainfile(filepath=str(salida))
    exportar_decorado.main()
