"""Generates the I.3 character models with MPFB2 (MakeHuman for Blender): personas/<clave>.blend.

Usage (from the animatic folder, with MPFB installed by personas/instalar.sh; without --factory-startup):
  Blender -b --python-exit-code 1 --python personas/generar.py -- madre
Each file holds the «Persona» collection with the «Persona» armature (the bones of Rigify's «Basic Human» metarig with
the same names, axes and rest direction) and its meshes. It faces −Y, feet at z = 0 and the tail of spine.006
(crown of the head) at 1.98 m: the animatic then scales it to the cast height, as with the mannequin.
"""

import importlib
import math
import re
import sys
from pathlib import Path

import addon_utils
import bpy
from mathutils import Matrix

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent))
from grupos import destino  # noqa: E402

ALTURA = 1.98
ALINEAR = ["thigh.L", "shin.L", "thigh.R", "shin.R", "upper_arm.L", "forearm.L", "upper_arm.R", "forearm.R"]  # parents first


def edad(anos: float) -> float:
    return (anos - 1) / 48 if anos < 25 else 0.5 + (anos - 25) / 130


# (subfolder, file, MPFB type, tint color or None, value: multiplies the lightness after tinting)
COMUNES = [("eyes", "low-poly.mhclo", "Eyes", None, 1.0), ("eyebrows", "eyebrow001.mhclo", "Eyebrows", None, 1.0),
           ("eyelashes", "eyelashes01.mhclo", "Eyelashes", None, 1.0),
           ("teeth", "teeth_base.mhclo", "Teeth", None, 1.0), ("tongue", "tongue01.mhclo", "Tongue", None, 1.0)]
FICHAS = {
    "madre": {"macros": {"gender": 0.0, "age": edad(55), "weight": 0.42, "muscle": 0.4},
              "piel": "middleage_caucasian_female.mhmat", "color_piel": "#d9b8a0",
              "prendas": [("clothes", "mindfront_f_dress_09.mhclo", "Clothes", "#1d1b1b", 1.0),
                          ("hair", "rehmanpolanski_hair_bun_brown.mhclo", "Hair", "#9c9892", 1.9),
                          ("clothes", "toigo_mj_cloth_shoes.mhclo", "Clothes", "#141414", 1.0)]},
    "hermana": {"macros": {"gender": 0.0, "age": edad(18), "weight": 0.45},
                "piel": "young_caucasian_female.mhmat", "color_piel": "#e6c4aa",
                "prendas": [("clothes", "mindfront_f_dress_11.mhclo", "Clothes", "#e6d0a2", 1.1),
                            ("hair", "elvs_wavy_bob.mhclo", "Hair", "#1a1514", 0.6),
                            ("clothes", "toigo_mj_cloth_shoes.mhclo", "Clothes", "#141414", 1.0)]},
    "carlos": {"macros": {"gender": 1.0, "age": edad(22), "weight": 0.42, "muscle": 0.45},
               "piel": "young_caucasian_male.mhmat", "color_piel": "#e3c2a8",
               "prendas": [("clothes", "toigo_male_suit_3.mhclo", "Clothes", "#a9aaa6", 2.8),
                           ("hair", "short02.mhclo", "Hair", "#d4ae5e", 2.4),
                           ("clothes", "shoes04.mhclo", "Clothes", None, 1.0)]},
}
RECURSOS = sorted({(sub, archivo) for f in FICHAS.values() for sub, archivo, *_ in COMUNES + f["prendas"]}
                  | {("skins", f["piel"]) for f in FICHAS.values()})


def mpfb(modulo: str, nombre: str):
    paquete = next((m for m in sys.modules if m.startswith("bl_ext.") and m.endswith(".mpfb")), None)
    if paquete is None:
        paquete = "bl_ext.blender_org.mpfb"
        addon_utils.enable(paquete, default_set=True)
    return getattr(importlib.import_module(f"{paquete}.{modulo}"), nombre)


def ruta_recurso(sub: str, archivo: str) -> str:
    ruta = mpfb("services.assetservice", "AssetService").find_asset_absolute_path(archivo, asset_subdir=sub)
    if not ruta:
        raise SystemExit(f"MPFB no encuentra {sub}/{archivo}: ejecuta personas/instalar.sh")
    return ruta


def reposo_de_serie() -> dict:
    """Direction and Z axis (roll) of each bone of the «Basic Human» metarig, the one the animatic moves."""
    bpy.ops.object.armature_basic_human_metarig_add()
    meta = bpy.context.active_object
    # Z axis in armature space: the Z column of matrix_local (Bone.z_axis is not in that space)
    reposo = {b.name: ((b.tail_local - b.head_local).normalized(), b.matrix_local.col[2].xyz.normalized())
              for b in meta.data.bones}
    datos = meta.data
    bpy.data.objects.remove(meta, do_unlink=True)
    bpy.data.armatures.remove(datos)
    return reposo


def vaciar() -> None:
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)


def rgba(hexa: str) -> tuple:
    h = hexa.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (1.0,)


def tenir(obj, hexa: str, valor: float) -> None:
    """Tints the color textures of the materials of `obj` (keeps their lightness and multiplies it by `valor`)."""
    color = rgba(hexa)
    for m in {s.material for s in obj.material_slots if s.material}:
        m.diffuse_color = color                                      # Workbench
        arbol = m.node_tree
        texturas = [n for n in arbol.nodes if n.type == "TEX_IMAGE" and n.image
                    and not re.search(r"normal|nor|bump|rough|spec|ao|alpha|opac|trans", n.image.name, re.I)]
        for tex in texturas:
            salidas = [enlace for enlace in arbol.links if enlace.from_socket == tex.outputs["Color"]]
            mezcla = arbol.nodes.new("ShaderNodeMix")
            mezcla.data_type, mezcla.blend_type = "RGBA", "COLOR"
            mezcla.inputs["Factor"].default_value = 1.0
            mezcla.inputs[7].default_value = color                   # B (RGBA)
            brillo = arbol.nodes.new("ShaderNodeHueSaturation")
            brillo.inputs["Value"].default_value = valor
            arbol.links.new(tex.outputs["Color"], mezcla.inputs[6])  # A (RGBA)
            arbol.links.new(mezcla.outputs[2], brillo.inputs["Color"])
            for enlace in salidas:
                arbol.links.new(brillo.outputs["Color"], enlace.to_socket)


def humano(ficha: dict, escala: float) -> tuple:
    HumanService = mpfb("services.humanservice", "HumanService")
    TargetService = mpfb("services.targetservice", "TargetService")
    macros = TargetService.get_default_macro_info_dict()
    macros.update(ficha["macros"])
    macros["race"] = {"caucasian": 1.0, "african": 0.0, "asian": 0.0}
    cuerpo = HumanService.create_human(macro_detail_dict=macros, scale=escala)
    HumanService.set_character_skin(ruta_recurso("skins", ficha["piel"]), cuerpo, skin_type="MAKESKIN")
    rig = HumanService.add_builtin_rig(cuerpo, "rigify.human")         # before the clothes: otherwise it gets no weights
    rig = rig or next(o for o in bpy.data.objects if o.type == "ARMATURE")
    for s in cuerpo.material_slots:
        if s.material:
            s.material.diffuse_color = rgba(ficha["color_piel"])      # Workbench; EEVEE uses the MPFB texture
    for sub, archivo, tipo, color, valor in COMUNES + ficha["prendas"]:
        antes = set(bpy.data.objects)
        HumanService.add_mhclo_asset(ruta_recurso(sub, archivo), cuerpo, asset_type=tipo, subdiv_levels=0,
                                     material_type="MAKESKIN")
        if color:
            for o in set(bpy.data.objects) - antes:
                if o.type == "MESH":
                    tenir(o, color, valor)
    return cuerpo, rig


def activar(obj) -> None:
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def preparar_mallas(rig) -> list:
    """Bakes the shape keys (the MPFB targets) and merges the DEF- groups into their bones."""
    huesos = {b.name for b in rig.data.bones if b.use_deform}
    mallas = [o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == rig]
    for o in mallas:
        if o.data.shape_keys:
            activar(o)
            bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
        for g in list(o.vertex_groups):
            d = destino(g.name, huesos)
            if d is None or d == g.name:
                continue
            dest = o.vertex_groups.get(d) or o.vertex_groups.new(name=d)
            for v in o.data.vertices:
                peso = next((e.weight for e in v.groups if e.group == g.index), 0.0)
                if peso:
                    actual = next((e.weight for e in v.groups if e.group == dest.index), 0.0)
                    dest.add([v.index], min(1.0, actual + peso), "REPLACE")
            o.vertex_groups.remove(g)
    return mallas


def alinear_reposo(rig, mallas: list, reposo: dict) -> None:
    """Sets arms and legs to the rest direction of the stock metarig (MPFB ships them hanging lower) and copies its axes:
    this way each poses.py channel rotates the same as on the mannequin."""
    activar(rig)
    bpy.ops.object.mode_set(mode="POSE")
    for n in ALINEAR:
        pb = rig.pose.bones[n]
        giro = (pb.tail - pb.head).normalized().rotation_difference(reposo[n][0])
        pb.matrix = Matrix.Translation(pb.head) @ giro.to_matrix().to_4x4() @ Matrix.Translation(-pb.head) @ pb.matrix
        bpy.context.view_layer.update()
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in mallas:
        activar(o)
        bpy.ops.object.modifier_apply(modifier=next(m.name for m in o.modifiers if m.type == "ARMATURE"))
    activar(rig)
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (_direccion, eje_z) in reposo.items():
        eb = rig.data.edit_bones.get(n)
        if eb:
            eb.align_roll(eje_z)
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in mallas:
        o.modifiers.new("Armature", "ARMATURE").object = rig
        o.modifiers.move(len(o.modifiers) - 1, 0)


def soltar_labio_superior(rig) -> None:
    """In the MPFB metarig the upper lips hang from jaw_master and would drop with the jaw (in the generated Rigify rig,
    intermediate bones that do not exist here share it out): they are parented to «face». Only the hierarchy changes."""
    activar(rig)
    bpy.ops.object.mode_set(mode="EDIT")
    cara = rig.data.edit_bones["face"]
    for nombre in ("lip.T.L", "lip.T.R"):
        hueso = rig.data.edit_bones[nombre]
        hueso.use_connect, hueso.parent = False, cara
    bpy.ops.object.mode_set(mode="OBJECT")


def crear_bocas(rig, mallas: list) -> None:
    """One «boca <x>» (mouth) shape key for each mouth shape in bocas.FORMAS on the meshes moved by the mouth bones
    (face, teeth, tongue): those bones are posed with the rest of the body at rest and the deformation is saved as a
    shape key."""
    import bocas
    huesos = {h for forma in bocas.FORMAS.values() for h in forma} | {"jaw_master", "teeth.B", "tongue"}
    caras = [o for o in mallas if huesos & {g.name for g in o.vertex_groups}]
    for nombre, forma in bocas.FORMAS.items():
        activar(rig)
        bpy.ops.object.mode_set(mode="POSE")
        for pb in rig.pose.bones:
            pb.rotation_mode, pb.rotation_euler = "XYZ", (0, 0, 0)
        for hueso, grados in forma.items():
            rig.pose.bones[hueso].rotation_euler = tuple(math.radians(g) for g in grados)
        bpy.ops.object.mode_set(mode="OBJECT")
        bpy.context.view_layer.update()
        for o in caras:
            activar(o)
            modificador = next(m.name for m in o.modifiers if m.type == "ARMATURE" and m.object == rig)
            bpy.ops.object.modifier_apply_as_shapekey(keep_modifier=True, modifier=modificador)
            o.data.shape_keys.key_blocks[-1].name = f"boca {nombre}"
    activar(rig)
    bpy.ops.object.mode_set(mode="POSE")
    for pb in rig.pose.bones:
        pb.rotation_euler = (0, 0, 0)
    bpy.ops.object.mode_set(mode="OBJECT")


def creditos(usados: list) -> None:
    """Author and license of each asset, read from the header of its .mhclo / .mhmat («# author …», «# license …»)."""
    filas = []
    for sub, archivo in usados:
        texto = Path(ruta_recurso(sub, archivo)).read_text(encoding="utf-8", errors="replace")
        autor = re.search(r"^#?\s*author\s+(.+)$", texto, re.M)
        licencia = re.search(r"^#?\s*license\s+(.+)$", texto, re.M)
        filas.append(f"| {sub}/{archivo} | {autor.group(1).strip() if autor else '—'} | "
                     f"{licencia.group(1).strip() if licencia else '—'} |")
    (AQUI / "CREDITOS.md").write_text("# Recursos de MakeHuman usados en las personas\n\n| Recurso | Autor | Licencia |\n"
                                      "|---|---|---|\n" + "\n".join(filas) + "\n\nLos que no traen autor son del pack de sistema de "
                                      "MakeHuman (makehuman_system_assets, CC0).\n", encoding="utf-8")


def main() -> None:
    clave = sys.argv[sys.argv.index("--") + 1]
    ficha = FICHAS[clave]
    addon_utils.enable("rigify", default_set=True)
    reposo = reposo_de_serie()
    cuerpo, rig = humano(ficha, 0.1)                                   # first pass: measure
    alto = (rig.matrix_world @ rig.data.bones["spine.006"].tail_local).z
    vaciar()
    cuerpo, rig = humano(ficha, 0.1 * ALTURA / alto)                    # second: crown of the head at 1.98 m
    mallas = preparar_mallas(rig)
    alinear_reposo(rig, mallas, reposo)
    soltar_labio_superior(rig)
    crear_bocas(rig, mallas)
    coronilla = (rig.matrix_world @ rig.data.bones["spine.006"].tail_local).z
    pie = rig.data.bones["foot.L"]
    assert abs(coronilla - ALTURA) < 0.01, f"coronilla a {coronilla:.3f} m"
    assert pie.tail_local.y < pie.head_local.y, "no mira hacia −Y"
    rig.name = rig.data.name = "Persona"
    coleccion = bpy.data.collections.new("Persona")
    bpy.context.scene.collection.children.link(coleccion)
    for o in [rig, *mallas]:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coleccion.objects.link(o)
    for o in [o for o in bpy.data.objects if o not in (rig, *mallas)]:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(AQUI / f"{clave}.blend"))
    creditos(RECURSOS)
    print(f"{clave}.blend: {len(mallas)} mallas, coronilla a {coronilla:.3f} m")


if __name__ == "__main__":
    main()
