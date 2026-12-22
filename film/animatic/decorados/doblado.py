"""Real folded clothes: the cloth pattern (patrones.py), face down, is folded along its real fold lines and
turned over, as clothes are folded at home. Each fold rotates the part on one side of the line by 180°: the
crease is a half cylinder (outer layers with a larger radius) and the folded part ends up on top of the cloth it
covers, one layer higher. Then, if requested, a short cloth relaxation (gravity, floor and self-collision)
settles the layers. Bound pieces (collar, placket, buttons, fringe, monogram) follow the cloth through their
Surface Deform. Runs inside Blender.
"""

import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, kdtree

import patrones

# Recipes. Each one gives the bending stiffness, the relaxation frames, the layer thickness, whether it starts
# face down, and the folds, in order. Poplin is soft; the ironed sheet is stiff: it is not relaxed and stays as
# a block. Each fold is (point on the line, normal toward the part being folded, which vertices it folds): None =
# all those on that side, or a condition on their position in the face-down pattern, with a margin because the
# grid vertices do not fall exactly.
CAMISA = {"rigidez": 0.3, "capa": 0.0025, "boca_abajo": True, "pliegues": [
    ((0.13, 0.0), (1, 0), None),                                            # right side to the center
    ((0.13, -0.03), (-1, 1), lambda x, y: x > patrones.CUERPO + 0.005),             # its sleeve, downward
    ((-0.13, 0.0), (-1, 0), None),                                          # left side
    ((-0.13, -0.03), (1, 1), lambda x, y: x < -patrones.CUERPO - 0.005),            # its sleeve
    ((0.0, -0.52), (0, -1), None),                                          # in thirds: the shirttail up
    ((0.0, -0.26), (0, -1), None)]}
JERSEY = {"rigidez": 1.0, "capa": 0.005, "boca_abajo": True, "pliegues": [
    ((0.14, 0.0), (1, 0), None),
    ((0.14, 0.02), (-1, 1), lambda x, y: x > 0.305),
    ((-0.14, 0.0), (-1, 0), None),
    ((-0.14, 0.02), (1, 1), lambda x, y: x < -0.305),
    ((0.0, -0.33), (0, -1), None)]}                                         # in half
# The freshly taken-out shirt, still to be folded: in half lengthwise and crosswise, sleeves any which way, soft
# and wrinkled (the initial noise breaks the symmetry and the longer relaxation creases it)
CAMISA_POR_DOBLAR = {"rigidez": 0.3, "relajacion": 40, "ruido": 0.004, "capa": 0.0025, "boca_abajo": False, "pliegues": [
    ((0.0, 0.0), (1, 0), None),
    ((0.0, -0.40), (0, -1), None),
    ((-0.30, 0.0), (-1, 0), lambda x, y: abs(x) > patrones.CUERPO + 0.005)]}
# The sheet, by halves, with the embroidered corner always in the still part: turned over, the monogram ends up on top
SABANA = {"rigidez": 3.0, "relajacion": 0, "capa": 0.0015, "boca_abajo": True, "pliegues": [
    ((0.0, 0.0), (1, 0), None), ((-0.6, 0.0), (1, 0), None), ((-0.9, 0.0), (1, 0), None),
    ((0.0, 0.0), (0, -1), None), ((0.0, 0.4), (0, -1), None)]}
BUFANDA = {"rigidez": 0.5, "capa": 0.005, "boca_abajo": False, "pliegues": [
    ((0.0, 0.0), (1, 0), None), ((-0.35, 0.0), (-1, 0), None)]}            # in half, and again
CALCETINES = {"rigidez": 0.5, "relajacion": 0, "capa": 0.004, "boca_abajo": False, "pliegues": []}    # the pair, flat, one on top of the other

PATRON = "patron"   # attribute holding the flat pattern mesh
VECINDAD = 0.03     # radius for finding which cloth lies under the folded part


def _coords(obj) -> list:
    return [v.co.copy() for v in obj.data.vertices]


def _poner(obj, coords) -> None:
    for v, c in zip(obj.data.vertices, coords):
        v.co = c
    obj.data.update()


def _plegar(coords, patron, punto, normal, que, capa) -> list:
    """A 180° fold along the line through `punto` with that normal (in XY)."""
    p0 = Vector((punto[0], punto[1], 0.0))
    n = Vector((normal[0], normal[1], 0.0)).normalized()
    d = [(c - p0).dot(n) if (c - p0).dot(n) > 0 and (que is None or que(*patron[i][:2])) else None
         for i, c in enumerate(coords)]
    movidos = [i for i, x in enumerate(d) if x is not None]
    if not movidos:
        return coords
    # the folded part rests on the highest point of the cloth it will cover (that of its footprint, already mirrored)
    arbol = kdtree.KDTree(len(movidos))
    for k, i in enumerate(movidos):
        c = coords[i]
        arbol.insert(Vector((c.x, c.y, 0.0)) - 2 * d[i] * n, k)
    arbol.balance()
    debajo = [coords[i].z for i, x in enumerate(d) if x is None
              and arbol.find(Vector((coords[i].x, coords[i].y, 0.0)))[2] < VECINDAD]
    tope_quieto = max(debajo) if debajo else min(c.z for c in coords) - capa
    tope_movido = max(coords[i].z for i in movidos)
    eje = (tope_quieto + tope_movido + capa) / 2
    nuevas = list(coords)
    for i in movidos:
        c, di = coords[i], d[i]
        pie = Vector((c.x, c.y, 0.0)) - di * n
        r = max(abs(eje - c.z), capa)
        th = di / r
        if th >= math.pi:                                   # past the crease: mirrored, on top
            xy = pie - (di - math.pi * r) * n
            z = 2 * eje - c.z
        else:                                               # in the crease: half cylinder
            xy = pie + r * math.sin(th) * n
            z = eje - (eje - c.z) * math.cos(th)
        nuevas[i] = Vector((xy.x, xy.y, z))
    return nuevas


def _dar_la_vuelta(coords) -> list:
    arriba = max(c.z for c in coords)
    return [Vector((-c.x, c.y, arriba - c.z)) for c in coords]


def _relajar(obj, capa: float, rigidez: float, fotogramas: int = 24) -> None:
    """Short cloth relaxation: gravity, floor and self-collision settle the layers without passing through each other."""
    escena = bpy.context.scene
    bpy.context.view_layer.update()
    suelo_z = min(c.z for c in _coords(obj))
    bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0, suelo_z - 0.001))
    suelo = bpy.context.active_object
    suelo.modifiers.new("choque", "COLLISION")
    suelo.collision.thickness_outer = 0.001
    suelo.collision.cloth_friction = 40
    tela = obj.modifiers.new("relajar", "CLOTH")
    while obj.modifiers[0] != tela:
        with bpy.context.temp_override(object=obj):
            bpy.ops.object.modifier_move_up(modifier="relajar")
    s, c = tela.settings, tela.collision_settings
    s.quality, s.mass, s.air_damping = 8, 0.15, 6
    s.tension_stiffness = s.compression_stiffness = 30
    s.bending_stiffness = rigidez
    c.distance_min = 0.001
    c.use_self_collision, c.self_distance_min, c.self_friction = True, capa * 0.6, 20
    tela.point_cache.frame_start, tela.point_cache.frame_end = 1, fotogramas
    grosor = obj.modifiers.get("grosor")
    antes_grosor = grosor.thickness if grosor else 0.0
    if grosor:                                  # without thickness, the first vertices of the output are those of the cloth
        grosor.thickness = 0.0
    antes = escena.frame_current
    escena.frame_start, escena.frame_end = 1, fotogramas
    for f in range(1, fotogramas + 1):
        escena.frame_set(f)
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = ev.to_mesh()
    finales = [m.vertices[i].co.copy() for i in range(len(obj.data.vertices))]
    ev.to_mesh_clear()
    obj.modifiers.remove(tela)
    if grosor:
        grosor.thickness = antes_grosor
    bpy.data.objects.remove(suelo, do_unlink=True)
    escena.frame_set(antes)
    _poner(obj, finales)


def doblar(obj, receta: dict, relajar: bool = True) -> None:
    """Folds the pattern mesh following the recipe and leaves it right side up, with the support plane at z = 0. The
    flat pattern stays in the "patron" attribute: it is the rest shape of the cloth if it is simulated later (no
    memory of the folds)."""
    coords = _coords(obj)
    plano = obj.data.attributes.get(PATRON) or obj.data.attributes.new(PATRON, "FLOAT_VECTOR", "POINT")
    plano.data.foreach_set("vector", [x for c in coords for x in c])
    if receta["boca_abajo"]:
        coords = [Vector((-c.x, c.y, -c.z)) for c in coords]
    patron = [c.copy() for c in coords]
    for punto, normal, que in receta["pliegues"]:
        coords = _plegar(coords, patron, punto, normal, que, receta["capa"])
    if receta["boca_abajo"]:
        coords = _dar_la_vuelta(coords)
    if receta.get("ruido"):
        azar = random.Random(len(coords))
        coords = [c + Vector((0, 0, azar.uniform(0, receta["ruido"]))) for c in coords]
    _poner(obj, coords)
    if relajar:
        if receta.get("relajacion", 24):
            _relajar(obj, receta["capa"], receta["rigidez"], receta.get("relajacion", 24))


def _colocar(obj, donde, giro: float):
    """Centers the garment on its origin, with the lowest point (with its thickness, and that of its pieces: a
    wrinkled collar can end up below) at z = 0, rotates it and puts it at `donde`."""
    bpy.context.view_layer.update()
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = ev.to_mesh()
    xs, ys, zs = ([v.co[k] for v in m.vertices] for k in range(3))
    ev.to_mesh_clear()
    for h in obj.children:                          # the children, in cloth space (they are at its origin)
        evh = h.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mh = evh.to_mesh()
        zs += [(obj.matrix_world.inverted() @ evh.matrix_world @ v.co).z for v in mh.vertices]
        evh.to_mesh_clear()
    centro = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs)))
    giro_m = Matrix.Rotation(giro, 3, "Z")         # the rotation goes into the mesh: the object stays unrotated (garments that get picked up
    _poner(obj, [giro_m @ (c - centro) for c in _coords(obj)])    # have "dejado" (put down) children with unrotated offsets)
    obj.location = donde
    return obj


def camisa_doblada(nombre, donde, giro=0.0, coleccion=None, relajar=True, **kw):
    obj = patrones.camisa(nombre, coleccion, **kw)
    doblar(obj, CAMISA, relajar)
    return _colocar(obj, donde, giro)


def camisa_por_doblar(nombre, donde, giro=0.0, coleccion=None, relajar=True, **kw):
    obj = patrones.camisa(nombre, coleccion, **kw)
    doblar(obj, CAMISA_POR_DOBLAR, relajar)
    return _colocar(obj, donde, giro)


def jersey_doblado(nombre, donde, giro=0.0, coleccion=None, relajar=True, **kw):
    obj = patrones.jersey(nombre, coleccion, **kw)
    doblar(obj, JERSEY, relajar)
    return _colocar(obj, donde, giro)


def sabana_doblada(nombre, donde, giro=0.0, coleccion=None, relajar=True):
    obj = patrones.sabana(nombre, coleccion)
    doblar(obj, SABANA, relajar)
    return _colocar(obj, donde, giro)


def bufanda_doblada(nombre, donde, giro=0.0, coleccion=None, relajar=True, **kw):
    obj = patrones.bufanda(nombre, coleccion, **kw)
    doblar(obj, BUFANDA, relajar)
    return _colocar(obj, donde, giro)


def calcetines_doblados(nombre, donde, giro=0.0, coleccion=None, relajar=True, **kw):
    """The pair, flat, one on top of the other and slightly offset, as they are packed in the suitcase."""
    a = patrones.calcetin(nombre, coleccion, **kw)
    b = patrones.calcetin(f"{nombre} otro", coleccion, **kw)
    alto = max(v.co.z for v in a.data.vertices) - min(v.co.z for v in a.data.vertices)
    b.data.transform(Matrix.Translation((0.008, -0.006, alto + CALCETINES["capa"] * 0.5)))
    bm = bmesh.new()                            # both in one mesh (no operators: they do not depend on the selection)
    bm.from_mesh(a.data)
    bm.from_mesh(b.data)
    bm.to_mesh(a.data)
    bm.free()
    malla_b = b.data
    bpy.data.objects.remove(b, do_unlink=True)
    bpy.data.meshes.remove(malla_b)
    doblar(a, CALCETINES, relajar)
    return _colocar(a, donde, giro)


def calcetines_colgando(nombre, donde, coleccion=None, **kw):
    """The pair held by the cuffs: the legs hang and the feet point forward (−y)."""
    a = calcetines_doblados(nombre, (0, 0, 0), 0.0, coleccion, **kw)
    arriba = max(v.co.y for v in a.data.vertices)
    a.data.transform(Matrix.Rotation(-math.pi / 2, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Translation((0, -arriba, 0)))
    a.location = donde
    return a
