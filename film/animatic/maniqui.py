"""The artist's mannequin: Rigify's «Basic Human» metarig with capsules and spheres parented to its bones.

Runs inside Blender. The metarig is 1.98 m tall and faces −Y; construir.py applies the scale for height.
"""

import addon_utils
import bmesh
import bpy
from mathutils import Matrix

# (bone, radius in meters at metarig scale, shape)
PIEZAS = [("spine", 0.13, "capsula"), ("spine.001", 0.14, "capsula"), ("spine.002", 0.15, "capsula"),
          ("spine.003", 0.16, "capsula"), ("spine.004", 0.05, "capsula"), ("spine.006", 0.115, "esfera")]
for _lado in "LR":
    PIEZAS += [(f"upper_arm.{_lado}", 0.05, "capsula"), (f"forearm.{_lado}", 0.045, "capsula"),
               (f"hand.{_lado}", 0.05, "esfera"), (f"thigh.{_lado}", 0.075, "capsula"),
               (f"shin.{_lado}", 0.06, "capsula"), (f"foot.{_lado}", 0.045, "capsula")]
ANCHO = {"normal": 1.0, "corpulento": 1.25, "encorvado": 1.0}


def color(hexa: str) -> tuple:
    h = hexa.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (1.0,)


def material(nombre: str, hexa: str):
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    m.diffuse_color = color(hexa)          # what Workbench paints with material color
    if m.node_tree:
        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            bsdf.inputs[0].default_value = color(hexa)   # Base Color, for EEVEE
    return m


def malla(nombre: str, construir) -> bpy.types.Object:
    datos = bpy.data.meshes.new(nombre)
    bm = bmesh.new()
    construir(bm)
    bm.to_mesh(datos)
    bm.free()
    return bpy.data.objects.new(nombre, datos)


def capsula(nombre: str, a, b, radio: float):
    largo = (b - a).length
    obj = malla(nombre, lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=radio, radius2=radio,
                                                         depth=largo + radio))
    obj.matrix_world = Matrix.LocRotScale((a + b) / 2, (b - a).to_track_quat("Z", "Y"), None)
    return obj


def esfera(nombre: str, centro, radio: float):
    obj = malla(nombre, lambda bm: bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=radio))
    obj.matrix_world = Matrix.Translation(centro)
    return obj


def emparentar(obj, arm, hueso: str) -> None:
    mundo = obj.matrix_world.copy()
    obj.parent, obj.parent_type, obj.parent_bone = arm, "BONE", hueso
    bpy.context.view_layer.update()
    obj.matrix_world = mundo


POLO = (0.8, 0.5, 0.5)         # elbow pole in armature space: outward, behind and below
ANGULO_POLO = -1.5708           # −90°: the elbow axis points to the pole


def brazos_ik(arm, coleccion) -> None:
    """IK from each forearm to an empty «<nombre> mano.L/R» (hand), with influence 0 until the motion asks for it.

    The pole is parented to the armature, behind and outward, so the elbows bend back and out.
    """
    for lado, signo in (("L", 1), ("R", -1)):
        objetivo = bpy.data.objects.new(f"{arm.name} mano.{lado}", None)
        polo = bpy.data.objects.new(f"{arm.name} polo.{lado}", None)
        for vacio in (objetivo, polo):
            vacio.empty_display_size = 0.05
            coleccion.objects.link(vacio)
        polo.parent = arm
        polo.location = (signo * POLO[0], POLO[1], POLO[2])
        ik = arm.pose.bones[f"forearm.{lado}"].constraints.new("IK")
        ik.name, ik.target, ik.pole_target, ik.pole_angle, ik.chain_count = "IK", objetivo, polo, ANGULO_POLO, 2
        ik.influence = 0.0


def rotulo(nombre: str, arm, coleccion):
    """The character's name floating above the head (follows the tail of spine.006)."""
    curva = bpy.data.curves.new(f"{nombre} rótulo", "FONT")
    curva.body, curva.size, curva.align_x = nombre, 0.13, "CENTER"
    texto = bpy.data.objects.new(f"{nombre} rótulo", curva)
    texto.visible_shadow = False
    texto.data.materials.append(material("rótulo", "#f2f2f2"))
    coleccion.objects.link(texto)
    sigue = texto.constraints.new("COPY_LOCATION")
    sigue.target, sigue.subtarget, sigue.head_tail, sigue.use_offset = arm, "spine.006", 1.0, True
    texto.location = (0, 0, 0.12)
    return texto


def crear(nombre: str, datos: dict, coleccion, rotulo_visible: bool = True) -> tuple:
    addon_utils.enable("rigify", default_set=True)
    bpy.ops.object.armature_basic_human_metarig_add()
    arm = bpy.context.active_object
    arm.name = arm.data.name = nombre
    for c in list(arm.users_collection):
        c.objects.unlink(arm)
    coleccion.objects.link(arm)
    arm.data.display_type = "STICK"
    bpy.context.view_layer.update()
    mat = material(f"{nombre} color", datos["color"])
    ancho = ANCHO.get(datos.get("figura", "normal"), 1.0)
    for hueso, radio, forma in PIEZAS:
        b = arm.data.bones[hueso]
        a, z = arm.matrix_world @ b.head_local, arm.matrix_world @ b.tail_local
        r = radio * (ancho if hueso.startswith("spine") and hueso != "spine.006" else 1.0)
        obj = capsula(f"{nombre} {hueso}", a, z, r) if forma == "capsula" else esfera(f"{nombre} {hueso}", (a + z) / 2, r)
        obj.data.materials.append(mat)
        coleccion.objects.link(obj)
        emparentar(obj, arm, hueso)
    if datos.get("falda"):
        cadera = arm.matrix_world @ arm.data.bones["spine"].head_local
        falda = malla(f"{nombre} falda", lambda bm: bmesh.ops.create_cone(bm, cap_ends=False, segments=16, radius1=0.30,
                                                                          radius2=0.17, depth=0.62))
        falda.matrix_world = Matrix.Translation((cadera.x, cadera.y, cadera.z - 0.30))
        falda.data.materials.append(mat)
        coleccion.objects.link(falda)
        emparentar(falda, arm, "spine")
    brazos_ik(arm, coleccion)
    return arm, (rotulo(nombre, arm, coleccion) if rotulo_visible else None)
