"""The clothes of the ironing room: cloth materials with Poly Haven textures (CC0), handkerchiefs, underpants and
tapes with soft wrinkles (bevel, subdivision and displacement), and piles. The really folded garments (shirts,
sheets, sweaters, scarf, socks) come from folding their patterns: doblado.py. Runs inside Blender.
"""

import math
import random
import sys
from pathlib import Path

import bpy

from comun import pieza

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "assets"))
import polyhaven  # noqa: E402

CAMISA, CINTA, LINO = "#ece7da", "#fbfbf7", "#efeadf"
# Poly Haven textures come with their own color (the poplin is lime green): turned gray and lightened to tint them
BRILLO = {"stretch_poplin": 1.9, "rough_linen": 1.4, "knitted_fleece": 1.3, "wool_boucle": 1.3, "gingham_check": 1.2}


def _rgba(hexa: str) -> tuple:
    h = hexa.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (1.0,)


def material_tela(nombre: str, textura: str, tinte: str = "#ffffff", escala: float = 8.0):
    """Cloth material: the Poly Haven texture box-projected with object coordinates (no UVs needed), turned gray,
    lightened and multiplied by the tint, with its normal and roughness. diffuse_color, for Workbench."""
    m = bpy.data.materials.get(nombre)
    if m:
        return m
    mapas = polyhaven.descargar_textura(textura)
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    arbol = m.node_tree
    bsdf = next(n for n in arbol.nodes if n.type == "BSDF_PRINCIPLED")
    coords, mapeo = arbol.nodes.new("ShaderNodeTexCoord"), arbol.nodes.new("ShaderNodeMapping")
    mapeo.inputs["Scale"].default_value = (escala, escala, escala)
    arbol.links.new(coords.outputs["Object"], mapeo.inputs["Vector"])

    def imagen(mapa: str, color: bool):
        nodo = arbol.nodes.new("ShaderNodeTexImage")
        nodo.image = bpy.data.images.load(str(mapas[mapa]), check_existing=True)
        if not color:
            nodo.image.colorspace_settings.name = "Non-Color"
        nodo.projection, nodo.projection_blend = "BOX", 0.25
        arbol.links.new(mapeo.outputs["Vector"], nodo.inputs["Vector"])
        return nodo

    mezcla = arbol.nodes.new("ShaderNodeMix")
    mezcla.data_type, mezcla.blend_type = "RGBA", "MULTIPLY"
    mezcla.inputs["Factor"].default_value = 1.0
    mezcla.inputs[7].default_value = _rgba(tinte)
    gris = arbol.nodes.new("ShaderNodeHueSaturation")               # the texture provides the weave; the tint, the color
    gris.inputs["Saturation"].default_value = 0.0
    gris.inputs["Value"].default_value = BRILLO.get(textura, 1.0)
    arbol.links.new(imagen("Diffuse", True).outputs["Color"], gris.inputs["Color"])
    arbol.links.new(gris.outputs["Color"], mezcla.inputs[6])
    arbol.links.new(mezcla.outputs[2], bsdf.inputs["Base Color"])
    arbol.links.new(imagen("Rough", False).outputs["Color"], bsdf.inputs["Roughness"])
    normal = arbol.nodes.new("ShaderNodeNormalMap")
    arbol.links.new(imagen("nor_gl", False).outputs["Color"], normal.inputs["Color"])
    arbol.links.new(normal.outputs["Normal"], bsdf.inputs["Normal"])
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.3
    m.diffuse_color = _rgba(tinte)
    return m


def vestir(obj, telas: dict) -> None:
    """Replaces the color materials of a piece (comun.pieza names them "<nombre> <color>") with cloth:
    {color: (texture, tint)}; colors not in `telas` are kept."""
    for i, m in enumerate(obj.data.materials):
        color = m.name.rsplit(" ", 1)[-1] if m else None
        if color in telas:
            textura, tinte = telas[color]
            obj.data.materials[i] = material_tela(f"tela {textura} {tinte}", textura, tinte)


def suavizar_tela(obj, arrugas: float = 0.0015) -> None:
    bisel = obj.modifiers.new("bisel", "BEVEL")
    bisel.width, bisel.segments, bisel.limit_method = 0.004, 2, "ANGLE"
    sub = obj.modifiers.new("subdivisión", "SUBSURF")
    sub.levels = sub.render_levels = 1
    textura = bpy.data.textures.get("arrugas") or bpy.data.textures.new("arrugas", "CLOUDS")
    textura.noise_scale = 0.04
    desplazar = obj.modifiers.new("arrugas", "DISPLACE")
    desplazar.texture, desplazar.strength, desplazar.texture_coords = textura, arrugas, "OBJECT"


def _prenda(nombre, partes, donde, giro, telas, coleccion, arrugas=0.0015):
    obj = pieza(nombre, partes, donde, giro, coleccion)
    vestir(obj, telas)
    suavizar_tela(obj, arrugas)
    return obj






def panuelo(nombre, donde, giro=0.0, coleccion=None):
    return _prenda(nombre, [("caja", LINO, (0.20, 0.20, 0.008), (0, 0, 0.004))], donde, giro,
                   {LINO: ("rough_linen", "#ffffff")}, coleccion, arrugas=0.0008)


def calzoncillos(nombre, donde, giro=0.0, coleccion=None):
    return _prenda(nombre, [("caja", CAMISA, (0.24, 0.18, 0.015), (0, 0, 0.0075))], donde, giro,
                   {CAMISA: ("stretch_poplin", "#ffffff")}, coleccion, arrugas=0.001)


def cinta(nombre, donde, giro=0.0, coleccion=None):
    return pieza(nombre, [("caja", CINTA, (0.30, 0.012, 0.0012), (0, 0, 0.0006))], donde, giro, coleccion)




HUNDE_CUELLO = 0.02


def puntos(o) -> list:
    """World-space vertices of the evaluated mesh (Surface Deform pieces, already where their cloth takes them)."""
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = ev.to_mesh()
    p = [ev.matrix_world @ v.co for v in m.vertices]
    ev.to_mesh_clear()
    return p


def monton(prefijo, fabrica, n, donde, semilla=0, coleccion=None, desorden=0.012, giro=0.0, desorden_giro=4.0,
           cuellos: bool = True) -> list:
    """n garments from `fabrica` stacked at `donde`, each slightly shifted and rotated (so they do not look cloned);
    `giro` (radians) rotates the whole pile, `desorden_giro` (degrees) is how much each garment varies. With
    `cuellos`, the next one also rests on the stiff collar of the one below; without it (wrinkled clothes, crushed
    collar), only on the cloth, and ignoring its peaks (wrinkles give way under the weight)."""
    rnd = random.Random(semilla)
    salida, z = [], donde[2]
    for i in range(n):
        x = donde[0] + rnd.uniform(-desorden, desorden)
        y = donde[1] + rnd.uniform(-desorden, desorden)
        o = fabrica(f"{prefijo} {i}", (x, y, z), giro + math.radians(rnd.uniform(-desorden_giro, desorden_giro)),
                    coleccion=coleccion)
        bpy.context.view_layer.update()
        alturas = sorted((o.matrix_world @ v.co).z for v in o.data.vertices)
        z = (alturas[-1] if cuellos else alturas[int(0.85 * len(alturas))]) + 0.001   # the wrinkled one gives way: without its peaks
        for h in (o.children if cuellos else []):   # the collar of the one below sinks a little into the one above, as in a real pile
            z = max(z, max(q.z for q in puntos(h)) - HUNDE_CUELLO)
        salida.append(o)
    return salida
