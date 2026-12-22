"""importar_polyhaven with a multi-part model: a rotated and moved parent empty, two child meshes that share data
(one with its own transform). A single mesh must remain, without the empty, with the same world bounding box."""

import math
import sys
import tempfile
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "decorados"))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import comun  # noqa: E402

fallos = []


def comprobar(nombre, condicion):
    if not condicion:
        fallos.append(nombre)


def caja_mundo(objetos):
    bpy.context.view_layer.update()
    puntos = [o.matrix_world @ v.co for o in objetos for v in o.data.vertices]
    return [round(min(p[i] for p in puntos), 4) for i in range(3)], [round(max(p[i] for p in puntos), 4) for i in range(3)]


with tempfile.TemporaryDirectory() as tmp:
    ruta = Path(tmp) / "modelo_1k.blend"
    datos = bpy.data.meshes.new("pieza")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=0.2)
    bm.to_mesh(datos)
    bm.free()
    padre = bpy.data.objects.new("raíz", None)
    padre.location, padre.rotation_euler = (1.0, 2.0, 0.0), (0, 0, math.radians(90))
    a, b = bpy.data.objects.new("pata A", datos), bpy.data.objects.new("pata B", datos)   # they share the mesh
    a.parent = b.parent = padre
    a.location = (0.3, 0.0, 0.1)
    b.location, b.scale = (-0.3, 0.0, 0.4), (1.0, 2.0, 1.0)
    coleccion = bpy.data.collections.new("modelo")
    bpy.context.scene.collection.children.link(coleccion)
    for o in (padre, a, b):
        coleccion.objects.link(o)
    esperada = caja_mundo([a, b])
    bpy.data.libraries.write(str(ruta), {padre, a, b})
    for o in (padre, a, b):
        bpy.data.objects.remove(o, do_unlink=True)
    antes = set(bpy.data.objects)
    sys.modules["polyhaven"] = types.SimpleNamespace(descargar=lambda asset, *a, **k: ruta)   # no network
    obj = comun.importar_polyhaven("modelo", "mueble", "#806040")
    nuevos = set(bpy.data.objects) - antes
    comprobar(f"una sola malla nueva ({sorted(o.name for o in nuevos)})", nuevos == {obj} and obj.type == "MESH")
    comprobar("se llama como se pide", obj.name == "mueble")
    comprobar("sin padre ni transformación", obj.parent is None and obj.matrix_world == obj.matrix_world.__class__())
    comprobar(f"misma caja en el mundo ({caja_mundo([obj])} frente a {esperada})", caja_mundo([obj]) == esperada)
    comprobar("las 16 esquinas de las dos patas", len(obj.data.vertices) == 16)
    comprobar("color de Workbench", all(abs(m.diffuse_color[0] - 0x80 / 255) < 1e-3 for m in obj.data.materials) or
              not obj.data.materials)

if fallos:
    print("FALLOS:\n  " + "\n  ".join(fallos))
    sys.exit(1)
print("importación correcta")
