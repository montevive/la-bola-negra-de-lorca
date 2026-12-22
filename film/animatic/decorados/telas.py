"""Cloth that hangs or drapes (a Blender cloth simulation run once and saved as a fixed mesh): the shirt hanging
from one hand, the one folded between both, the one sewn on the lap and the hanging scarf.

Origin at the grip point, in the character's frame (faces −Y; z up). Runs inside Blender.
"""

import random

import bmesh
import bpy
from mathutils import Vector

from comun import pieza
from ropa import CAMISA, material_tela

PASO = 0.02


def _rejilla(nombre: str, dentro, ancho: float, alto: float, plano: str = "XZ"):
    """Quad mesh with step PASO m of the cells whose center satisfies `dentro(u, v)` (u across, v downward)."""
    bm, verts = bmesh.new(), {}
    nu, nv = int(ancho / PASO) + 1, int(alto / PASO) + 1

    rnd = random.Random(len(nombre))

    def vert(i, j):
        if (i, j) not in verts:
            u, v, w = -ancho / 2 + i * PASO, -j * PASO, rnd.uniform(-0.003, 0.003)   # cloth is never completely flat:
            verts[(i, j)] = bm.verts.new((u, w, v) if plano == "XZ" else (u, v, w))  # without this it does not fold out of plane
        return verts[(i, j)]
    for i in range(nu - 1):
        for j in range(nv - 1):
            if dentro(-ancho / 2 + (i + 0.5) * PASO, (j + 0.5) * PASO):
                bm.faces.new([vert(i, j), vert(i + 1, j), vert(i + 1, j + 1), vert(i, j + 1)])
    malla = bpy.data.meshes.new(nombre)
    bm.to_mesh(malla)
    bm.free()
    return malla


def _silueta_camisa(u: float, v: float, largo: float) -> bool:
    cuerpo = abs(u) <= 0.26 and v <= largo
    mangas = abs(u) <= 0.48 and v <= 0.18
    return cuerpo or mangas


def _simular(nombre: str, malla, pines: list, fotogramas: int = 120, colision=None, coleccion=None):
    obj = bpy.data.objects.new(nombre, malla)
    (coleccion or bpy.context.scene.collection).objects.link(obj)
    grupo = obj.vertex_groups.new(name="agarre")
    for v in malla.vertices:
        if any((v.co - Vector(p)).length < PASO * 0.75 for p in pines):
            grupo.add([v.index], 1.0, "REPLACE")
    tela = obj.modifiers.new("tela", "CLOTH")
    s = tela.settings
    s.quality, s.mass, s.tension_stiffness, s.bending_stiffness, s.vertex_group_mass = 6, 0.15, 15, 0.5, "agarre"
    s.air_damping = 6.0                                     # let it settle while hanging, without swinging like a pendulum
    tela.collision_settings.use_self_collision = True
    tela.collision_settings.self_distance_min = 0.003        # with 1.5 cm (the default) and 2 cm cells, it shrinks
    tela.collision_settings.distance_min = 0.004
    if colision is not None:
        colision.modifiers.new("colisión", "COLLISION")
        colision.collision.thickness_outer = 0.004           # with the default margin (2 cm) the cloth gets flung away
    escena = bpy.context.scene
    escena.frame_start, escena.frame_end = 1, fotogramas
    for f in range(1, fotogramas + 1):
        escena.frame_set(f)
    with bpy.context.temp_override(object=obj, active_object=obj, selected_objects=[obj]):
        bpy.ops.object.modifier_apply(modifier="tela")
    escena.frame_set(1)
    if obj.vertex_groups.get("agarre"):                    # the earlier reference is no longer valid after applying
        obj.vertex_groups.remove(obj.vertex_groups["agarre"])
    obj.data.materials.append(material_tela("tela stretch_poplin #ffffff", "stretch_poplin", "#ffffff"))
    sub = obj.modifiers.new("subdivisión", "SUBSURF")
    sub.levels = sub.render_levels = 1
    obj.modifiers.new("grosor", "SOLIDIFY").thickness = 0.002
    return obj


def camisa_colgando(nombre, coleccion=None):
    malla = _rejilla(nombre, lambda u, v: _silueta_camisa(u, v, 0.72), 0.96, 0.74)
    return _simular(nombre, malla, [(-0.04, 0.0, 0.0), (0.04, 0.0, 0.0)], coleccion=coleccion)   # by the collar


def camisa_entre_manos(nombre, coleccion=None):
    malla = _rejilla(nombre, lambda u, v: _silueta_camisa(u, v, 0.36), 0.96, 0.38)      # folded in half
    return _simular(nombre, malla, [(-0.10, 0.0, 0.0), (0.10, 0.0, 0.0)], coleccion=coleccion)


def bufanda_colgando(nombre, coleccion=None):
    malla = _rejilla(nombre, lambda u, v: abs(u) <= 0.09 and v <= 0.70, 0.20, 0.72)
    obj = _simular(nombre, malla, [(-0.04, 0.0, 0.0), (0.04, 0.0, 0.0)], coleccion=coleccion)
    obj.data.materials[0] = material_tela("tela knitted_fleece #8a8478", "knitted_fleece", "#8a8478")
    return obj


def camisa_en_regazo(nombre, coleccion=None):
    """Gathered on the knees (52 × 45 cm, sleeves tucked in; a 50 × 42 cm box about 3 cm below the hands), with the
    tape at the collar and the needle."""
    rodillas = pieza(f"{nombre} rodillas", [("caja", "#000000", (0.58, 0.52, 0.04), (0, -0.235, -0.05))], (0, 0, 0),
                     coleccion=coleccion)
    malla = _rejilla(nombre, lambda u, v: abs(u) <= 0.26 and v <= 0.45, 0.54, 0.47, plano="XY")   # sleeves tucked in
    for v in malla.vertices:
        v.co.z = -0.02                                      # 1 cm above the knees: it only settles
    obj = _simular(nombre, malla, [], fotogramas=20, colision=rodillas, coleccion=coleccion)
    bpy.data.objects.remove(rodillas, do_unlink=True)
    abajo = min(v.co.z for v in obj.data.vertices)          # the cloth bounces as it settles: this rests it on the knees
    for v in obj.data.vertices:
        v.co.z += -0.03 - abajo
    cinta = pieza(f"{nombre} cinta", [("caja", "#fbfbf7", (0.16, 0.012, 0.0012), (0, 0, 0))], (0, -0.03, 0.002),
                  coleccion=coleccion)
    aguja = pieza(f"{nombre} aguja", [("cilindro", "#c0c4c8", (0.0006, 0.045), (0, 0, 0))], (0.04, -0.03, 0.004),
                  coleccion=coleccion)
    aguja.rotation_euler = (0, 1.5708, 0.3)
    for hijo in (cinta, aguja):
        hijo.parent = obj
    return obj
