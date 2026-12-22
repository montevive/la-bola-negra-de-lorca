"""A minimal person that meets the personas/<clave>.blend contract, to test loading without MPFB: the «Basic
Human» metarig named «Persona», a trunk and a left arm deformed by it, in the «Persona» collection."""

from pathlib import Path

import addon_utils
import bmesh
import bpy


def _malla(nombre: str, centro, medidas, grupo: str, arm):
    datos = bpy.data.meshes.new(nombre)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = (centro[0] + v.co.x * medidas[0], centro[1] + v.co.y * medidas[1], centro[2] + v.co.z * medidas[2])
    bm.to_mesh(datos)
    bm.free()
    obj = bpy.data.objects.new(nombre, datos)
    obj.vertex_groups.new(name=grupo).add(range(len(datos.vertices)), 1.0, "REPLACE")
    obj.parent = arm
    obj.modifiers.new("Armature", "ARMATURE").object = arm
    obj.shape_key_add(name="Basis")
    abierta = obj.shape_key_add(name="boca a")
    for p in abierta.data:
        p.co.z -= 0.01
    return obj


def crear_blend(ruta: Path) -> None:
    addon_utils.enable("rigify", default_set=True)
    bpy.ops.object.armature_basic_human_metarig_add()
    arm = bpy.context.active_object
    arm.name = arm.data.name = "Persona"
    coleccion = bpy.data.collections.new("Persona")
    for o in (arm, _malla("cuerpo", (0, 0, 1.3), (0.35, 0.2, 0.6), "spine.002", arm),
              _malla("brazo", (0.45, 0.06, 1.45), (0.3, 0.08, 0.08), "upper_arm.L", arm)):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coleccion.objects.link(o)
    bpy.data.libraries.write(str(ruta), {coleccion})
    for o in list(coleccion.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(coleccion)
