"""Builds the ironing room (I.3) on a clean copy of the previs bedroom.

Usage (from the animatic folder):
  Blender -b ../previz/casa-granada.blend --python-exit-code 1 --python preparar_decorado.py -- Dormitorio noche decorados/plancha.blend
  Blender -b decorados/plancha.blend --python-exit-code 1 --python decorados/plancha.py
  Blender -b decorados/plancha.blend --python-exit-code 1 --python exportar_decorado.py

Starting measurements (from the previs): 4.5 × 4.5 m room centered on the origin (ceiling at 3.2 m); walnut chest
at the back left (x −1.7..−0.7, y 1.25..1.75) with the lid open; door in the left wall (x −2.25, y −1.75..−0.85)
leading to a hallway; nightstand with a lamp at the back right. The bed, headboard and nightstand lamp are
removed: no one sleeps here, and the light is a bulb hanging from the ceiling. Furniture from Poly Haven (CC0)
and our own (muebles.py), each within the floor footprint of the piece it replaces, so paths and timeline do not
change.
"""

import math
import sys
from pathlib import Path

import bmesh
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doblado  # noqa: E402
import muebles  # noqa: E402
import patrones  # noqa: E402
import ropa  # noqa: E402
import telas  # noqa: E402
import utiles  # noqa: E402
from mathutils import Matrix  # noqa: E402
from comun import (MADERA_MESA, camara, caja, encajar, importar_polyhaven, marca, material, mover_a,  # noqa: E402
                   orientar_respaldo, subir_asiento)

BOMBILLA_XY, BOMBILLA_Z, BOMBILLA_W = (0.5, 0.75), 2.25, 120.0
MANTA, SABANA, CUERO_MALETA, CAL, METAL = "#6e6250", "#ece8de", "#6b3d22", "#efece4", "#8a8f94"


def disco(nombre: str, centro, radio: float, color: str):
    malla = bpy.data.meshes.new(nombre)
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=24, radius=radio)
    bm.to_mesh(malla)
    bm.free()
    obj = bpy.data.objects.new(nombre, malla)
    obj.location = centro
    obj.data.materials.append(material(nombre, color))
    bpy.context.scene.collection.objects.link(obj)
    return obj


def apoyar(obj, base_z: float) -> None:
    """Leaves the origin where it was (the timeline uses it) and raises or lowers the mesh so its base (with its
    thickness) is at base_z."""
    bpy.context.view_layer.update()
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = ev.to_mesh()
    abajo = min((ev.matrix_world @ v.co).z for v in m.vertices)
    ev.to_mesh_clear()
    obj.data.transform(Matrix.Translation((0, 0, base_z - abajo)))


def tope(objs: list, x: float, y: float) -> float:
    """The highest point of the meshes that have (x, y) inside their floor footprint (0 if none)."""
    bpy.context.view_layer.update()
    alto = 0.0
    for o in objs:
        puntos = [o.matrix_world @ v.co for v in o.data.vertices]
        if min(q.x for q in puntos) <= x <= max(q.x for q in puntos) and min(q.y for q in puntos) <= y <= max(q.y for q in puntos):
            alto = max(alto, max(q.z for q in puntos))
    return alto


def atrezo_y_objetos(origen_maleta) -> None:
    """The handled objects (rebuilt, in their place), their variants, the gesture garments and the props by state:
    what is on the table, in the suitcase and in the chest in each stretch of I.3."""
    objetos = bpy.data.collections["Objetos"]
    for viejo in ("bufanda", "papel de estraza", "bolas", "calcetines", "tijeras", "camisa", "azahar"):
        if viejo in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[viejo], do_unlink=True)
    for o in [o for o in bpy.data.objects if o.name.startswith("bola de alcanfor")]:
        bpy.data.objects.remove(o, do_unlink=True)

    raiz = bpy.data.collections.new("Atrezo")
    bpy.context.scene.collection.children.link(raiz)
    estados = {}
    for nombre in ("maleta-poca", "maleta-media", "maleta-llena", "maleta-tapada", "maleta-cerrada"):
        estados[nombre] = bpy.data.collections.new(nombre)
        raiz.children.link(estados[nombre])

    def en(nombres, objs):
        for o in objs:
            for q in [o, *o.children_recursive]:
                for c in list(q.users_collection):
                    c.objects.unlink(q)
                for n in nombres:
                    estados[n].objects.link(q)
        return objs

    # Chest: pile A (under the socks and the scarf) and pile B (under the mothballs, with the sweaters on top)
    arca_a = en(["maleta-poca", "maleta-media", "maleta-llena"],
                ropa.monton("sábanas arca", doblado.sabana_doblada, 6, (-1.30, 1.50, 0.092), semilla=11, desorden=0.004,
                            desorden_giro=0.8))
    arca_b = ropa.monton("ropa José Manuel", doblado.sabana_doblada, 4, (-0.93, 1.50, 0.092), semilla=13, desorden=0.004,
                         desorden_giro=0.8)
    en(["maleta-poca", "maleta-media", "maleta-llena"], arca_b)
    z = tope(arca_b, -0.93, 1.50) + 0.001
    jerseis = [doblado.jersey_doblado("jersey gris", (-0.93, 1.50, z), 0.03)]
    jerseis.append(doblado.jersey_doblado("jersey cuello alto", (-0.93, 1.50, tope(jerseis, -0.93, 1.50) + 0.001), -0.04,
                                          cuello_alto=True, tinte="#3f4248"))
    en(["maleta-poca", "maleta-media"], jerseis)
    en(["maleta-tapada", "maleta-cerrada"], ropa.monton("sábanas al final", doblado.sabana_doblada, 3, (-1.30, 1.50, 0.092),
                                                        semilla=17, desorden=0.004, desorden_giro=0.8))

    # Handled objects: same name and origin as before; the mesh, resting on whatever is below
    bajo_a = tope(arca_a, -1.30, 1.50) + 0.001
    bajo_b = tope(arca_b + jerseis, -0.97, 1.50) + 0.001
    for obj, base in ((doblado.bufanda_doblada("bufanda", (-1.2, 1.5, 0.45), math.pi / 2, objetos), bajo_a),
                      (utiles.papel_cerrado("bolas", (-1.0, 1.45, 0.42), objetos), bajo_b),
                      (utiles.tijeras("tijeras", (0.325, 0.575, 0.835), objetos), 0.831),
                      (doblado.camisa_doblada("camisa", (1.075, 0.75, 0.845), coleccion=objetos), 0.832),
                      (utiles.azahar("azahar", (-0.725, 0.30, 0.03), objetos), 0.0)):
        apoyar(obj, base)
    bpy.data.objects["camisa"]["tela"] = "algodon"    # cloth simulated when picked up (telas_escena.py)
    bpy.data.objects["bufanda"]["tela"] = "lana"
    bpy.context.view_layer.update()                    # the socks, on top of the scarf (they are picked up first: P21 and P27)
    encima_bufanda = max((bpy.data.objects["bufanda"].matrix_world @ v.co).z for v in bpy.data.objects["bufanda"].data.vertices)
    apoyar(doblado.calcetines_doblados("calcetines", (-1.375, 1.475, 0.41), math.pi / 2, objetos), max(bajo_a, encima_bufanda + 0.001))

    def variante(objeto, forma, obj):
        obj.name = f"{objeto} ({forma})"
        for q in [obj, *obj.children_recursive]:
            for c in list(q.users_collection):
                c.objects.unlink(q)
            objetos.objects.link(q)
        obj.parent, obj.location = bpy.data.objects[objeto], (0, 0, 0)
    variante("camisa", "mano", telas.camisa_colgando("camisa colgando"))
    variante("calcetines", "mano", doblado.calcetines_colgando("calcetines colgando", (0, 0, 0)))
    variante("bufanda", "mano", telas.bufanda_colgando("bufanda colgando"))
    variante("bolas", "mano", utiles.papel_abierto("papel en mano", (0, 0, 0)))
    variante("bolas", "dejado", utiles.papel_abierto("papel dejado", (0, 0, 0)))
    bpy.data.objects["bolas (mano)"].location = (0, 0, -0.02)          # the open paper, in the hand
    # "dejado" (put down) shapes: base flush with the surface of their mark and, on the table, spread out so they do
    # not touch (the shot list puts them all on mark "mesa", 0.80 × 0.80 at z 0.83; the scarf and orange blossom, on
    # "encima-maleta" (on the suitcase), z 0.82)
    variante("camisa", "dejado", doblado.camisa_doblada("camisa dejada", (0, 0, 0)))
    variante("calcetines", "dejado", doblado.calcetines_doblados("calcetines dejados", (0, 0, 0)))
    variante("tijeras", "dejado", utiles.tijeras("tijeras dejadas", (0, 0, 0)))
    variante("bufanda", "dejado", doblado.bufanda_doblada("bufanda dejada", (0, 0, 0), math.pi / 2))
    variante("azahar", "dejado", utiles.azahar("azahar dejado", (0, 0, 0)))
    for nombre, (dx, dy) in (("camisa", (-0.03, -0.18)), ("bolas", (0.29, -0.16)), ("calcetines", (0.05, 0.13)),
                             ("tijeras", (0.25, 0.15))):
        bpy.data.objects[f"{nombre} (dejado)"].location = (dx, dy, 0.002)

    prendas = bpy.data.collections.new("Prendas")
    bpy.context.scene.collection.children.link(prendas)
    # the one being folded is cloth (one for each time it is folded, hanging from both hands); the one being sewn,
    # almost still on the lap, an already simulated shape
    for nombre, fabrica in (("camisa doblándose", patrones.camisa), ("camisa cosiéndose", telas.camisa_en_regazo)):
        o = fabrica(nombre, prendas)
        if fabrica is patrones.camisa:
            o["tela"] = "algodon"
        for q in [o, *o.children]:
            for c in list(q.users_collection):
                c.objects.unlink(q)
            prendas.objects.link(q)
            q.hide_render = q.hide_viewport = True

    # Table: the pile to be folded (at the end, away from where things are put down) shrinks and the folded one
    # grows; at the end, almost empty
    for n_doblar, n_dobladas, cuales in ((6, 2, ["maleta-poca"]), (4, 4, ["maleta-media"]), (1, 2, ["maleta-llena", "maleta-tapada"])):
        clave = cuales[0]
        en(cuales, ropa.monton(f"por doblar {clave}", doblado.camisa_por_doblar, n_doblar, (1.62, 0.84, 0.832), semilla=len(clave),
                               desorden=0.03, giro=0.15, desorden_giro=8, cuellos=False))
        en(cuales, ropa.monton(f"dobladas {clave}", doblado.camisa_doblada, n_dobladas, (0.48, 0.95, 0.832), semilla=7))
    # Suitcase: two growing piles; when full, they stick out over the rim (the suitcase will not close)
    for capas, cuales in ((1, ["maleta-poca"]), (3, ["maleta-media"]), (6, ["maleta-llena", "maleta-tapada", "maleta-cerrada"])):
        for lado, x in (("izquierda", 0.67), ("derecha", 1.03)):
            en(cuales, ropa.monton(f"maleta {cuales[0]} {lado}", doblado.camisa_doblada, capas, (x, -1.015, 0.489),
                                   semilla=capas + len(lado), desorden=0.006))
    # The suitcase: lids and straps by state
    en(["maleta-poca", "maleta-media", "maleta-llena"], [muebles.maleta_tapa_abierta("maleta tapa abierta", origen_maleta, 0.47),
                                                        muebles.maleta_correas_colgando("maleta correas colgando", origen_maleta, 0.47)])
    en(["maleta-tapada"], [muebles.maleta_tapa_bajada("maleta tapa bajada", origen_maleta, 0.47),
                           muebles.maleta_correas_colgando("maleta correas colgando 2", origen_maleta, 0.47)])
    en(["maleta-cerrada"], [muebles.maleta_tapa_bajada("maleta tapa cerrada", origen_maleta, 0.47),
                            muebles.maleta_correas_abrochadas("maleta correas abrochadas", origen_maleta, 0.47)])
    # The scarf and orange blossom put down on "encima-maleta" rest on the clothes of the full suitcase, on the
    # highest point of the clothes under their footprint, collars included (the orange blossom, to one side)
    pilas = [o for o in estados["maleta-llena"].all_objects if o.type == "MESH" and o.name.startswith("maleta maleta-llena")]
    bpy.context.view_layer.update()
    puntos = [q for o in pilas for q in ropa.puntos(o)]
    marca_xyz = (0.85, -1.07, 0.82)
    for nombre, dx in (("bufanda", 0.15), ("azahar", -0.18)):
        d = bpy.data.objects[f"{nombre} (dejado)"]
        ev = d.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m = ev.to_mesh()
        local = [v.co.copy() for v in m.vertices]
        ev.to_mesh_clear()
        x0, x1 = (marca_xyz[0] + dx + f(v.x for v in local) for f in (min, max))
        y0, y1 = (marca_xyz[1] + f(v.y for v in local) for f in (min, max))
        arriba = max((q.z for q in puntos if x0 <= q.x <= x1 and y0 <= q.y <= y1), default=marca_xyz[2])
        d.location = (dx, 0.0, arriba + 0.001 - marca_xyz[2] - min(v.z for v in local))


def main() -> None:
    for nombre in ("cama", "cabecero", "lámpara pie", "lámpara pantalla", "arca", "tapa del arca"):
        bpy.data.objects.remove(bpy.data.objects[nombre], do_unlink=True)
    bpy.data.objects.remove(bpy.data.objects["Luz de la lámpara"], do_unlink=True)

    # Long table with blanket and sheet; two chairs with the suitcase on top; the Sister's stool (each piece within
    # the same floor footprint as before: so paths and timeline do not change)
    mesa = importar_polyhaven("wooden_table_02", "mesa larga", MADERA_MESA)
    encajar(mesa, (0.0, 0.40, 0.0), (2.0, 1.20, 0.80))
    muebles.pano("manta", (-0.02, 0.38), (2.02, 1.22), 0.82, 0.30, MANTA)
    caja("sábana", (0.2, 0.5, 0.82), (1.6, 1.1, 0.83), SABANA)
    for i, x in enumerate((0.30, 0.95)):
        silla = importar_polyhaven("painted_wooden_chair_01", f"silla {i}", "#8a7a66")
        orientar_respaldo(silla)
        encajar(silla, (x, -1.36, 0.0), (x + 0.45, -0.85, 0.92))
        subir_asiento(silla, 0.47)
    origen_maleta = (0.85, -1.07, 0.64)
    muebles.maleta_cuerpo("maleta", origen_maleta, 0.47, bpy.data.collections["Objetos"])
    taburete = importar_polyhaven("wooden_stool_01", "taburete", MADERA_MESA)
    encajar(taburete, (-0.58, 0.12, 0.0), (-0.22, 0.48, 0.45))
    muebles.cubo("cubo", (1.08, -0.32), (1.32, -0.08), 0.28)
    muebles.arca("arca", (-1.7, 1.25), (-0.7, 1.75))
    disco("mancha de humedad", (1.2, -0.2, 3.19), 0.35, "#b5a684").rotation_euler = (math.pi, 0, 0)
    disco("cerco de la mancha", (1.2, -0.2, 3.192), 0.42, "#7a5f3e").rotation_euler = (math.pi, 0, 0)
    muebles.interruptor("interruptor", (-2.235, -0.51, 1.31), bpy.data.collections["Objetos"])
    # "Una bombilla sin tulipa. Domingo, de noche." (A bare bulb. Sunday, night.): the only light, hung over the
    # table where the Mother folds (she holds a shirt up to it); out of frame for "madre" and "hacia-techo". The light
    # bounces off the whitewash (raytracing) and the world adds no ambient light.
    luz = muebles.bombilla("bombilla", BOMBILLA_XY, 3.2, BOMBILLA_Z, energia=BOMBILLA_W)
    bpy.data.collections["noche"].objects.link(luz)
    bpy.context.scene.eevee.use_raytracing = True
    fondo = next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == "BACKGROUND")
    fondo.inputs["Strength"].default_value = 0.01
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("pared", "techo"))]:
        o.data.materials.clear()
        o.data.materials.append(material("cal", CAL))                 # whitewashed walls

    # Objects that are picked up or looked at
    atrezo_y_objetos(origen_maleta)

    # Marks: whoever arrives faces local −Y (0 = toward −Y; π = toward +Y; π/2 = toward +X; −π/2 = toward −X)
    marca("ante-mesa", (0.70, 0.05, 0.0), math.pi)
    marca("ante-maleta", (0.85, -0.45, 0.0), 0.0)
    marca("ante-correa", (0.40, -0.45, 0.0), 0.0)                       # kneeling before the left strap (P31): clear of
                                                                        # the "hacia-maleta" line and 0.6 m from where the Sister sits
    marca("sobre-maleta", (0.85, -0.82, 0.0), math.pi, asiento=0.80)       # the hips move 0.25 m back: onto the suitcase
    marca("ante-arca", (-1.20, 0.90, 0.0), math.pi)
    marca("en-taburete", (-0.40, 0.55, 0.0), math.pi, asiento=0.45)
    marca("puerta", (-2.20, -1.30, 0.0), math.pi / 2, puerta=True)
    marca("en-la-puerta", (-1.85, -1.30, 0.0), math.pi / 2)
    marca("ante-interruptor", (-1.85, -0.51, 0.0), -math.pi / 2)
    marca("mesa", (0.80, 0.80, 0.83), 0.0)
    marca("encima-maleta", (0.85, -1.07, 0.82), 0.0)
    marca("mancha", (1.2, -0.2, 3.19), 0.0)

    # Cameras: Mother and Sister work facing the table and the chest (+Y); the dialogue ones, behind the table, on the
    # same side. The wide one too, from the corner behind the table (it used to be in the opposite corner: cutting to
    # the close-ups crossed the line and the two swapped sides on screen). It sees the table, both women, the chest, the
    # suitcase and the door
    cabeza_madre, cabeza_hermana_sentada = (0.70, 0.05, 1.50), (-0.40, 0.30, 1.08)
    camara("general", 24, (2.05, 2.05, 2.25), (-0.2, -0.4, 0.7))
    camara("madre", 50, (0.9, 1.9, 1.55), cabeza_madre)
    camara("madre-cerrado", 85, (0.9, 1.9, 1.55), cabeza_madre)
    camara("hermana", 50, (-0.1, 1.95, 1.3), cabeza_hermana_sentada)
    camara("hermana-cerrado", 85, (-0.1, 1.95, 1.3), cabeza_hermana_sentada)
    camara("hacia-arca", 30, (0.6, 1.5, 1.65), (-1.2, 1.1, 1.1))           # she comes in from the left and her head is visible
    camara("hermana-arca", 28, (-0.1, 1.45, 1.5), (-1.2, 0.95, 1.3))       # standing before the chest (camera "hermana" looks at the stool)
    camara("hacia-puerta", 35, (1.2, -1.7, 1.6), (-2.25, -1.3, 1.2))
    camara("hacia-maleta", 35, (2.0, -0.35, 1.6), (0.8, -0.95, 0.7))
    camara("hacia-techo", 35, (0.6, 0.6, 1.5), (1.2, -0.2, 3.2))
    bpy.context.scene.camera = bpy.data.objects["general"]

    for c in [c for c in bpy.data.collections if not c.all_objects and c.name not in ("Marcas", "Cámaras", "Objetos", "Luces")]:
        bpy.data.collections.remove(c)
    bpy.ops.file.pack_all()
    sueltas = [i.name for i in bpy.data.images if i.source == "FILE" and not i.packed_file]
    if sueltas:
        raise SystemExit(f"texturas sin empaquetar: {sueltas}")
    bpy.ops.wm.save_mainfile()
    print("plancha montada")


if __name__ == "__main__":
    main()
