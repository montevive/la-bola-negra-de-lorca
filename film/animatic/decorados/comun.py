"""What the set-building scripts share: boxes, objects, marks and cameras (runs inside Blender)."""

import math

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

MADERA_OSCURA, MADERA_MESA, CUERO = "#4a3426", "#6b4a33", "#5a2e22"


def material(nombre: str, hexa: str):
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    h = hexa.lstrip("#")
    m.diffuse_color = tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (1.0,)   # what Workbench paints
    bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m.node_tree else None
    if bsdf:
        bsdf.inputs[0].default_value = m.diffuse_color   # Base Color: without this, it renders white in EEVEE
    return m


def caja(nombre: str, minimo, maximo, color: str, coleccion=None):
    """Box from its minimum/maximum corners, with the origin at its center."""
    a, b = Vector(minimo), Vector(maximo)
    obj = bpy.data.objects.get(nombre)
    if obj:
        bpy.data.objects.remove(obj, do_unlink=True)
    malla = bpy.data.meshes.new(nombre)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.to_mesh(malla)
    bm.free()
    malla.transform(Matrix.Diagonal((*(b - a), 1)))
    obj = bpy.data.objects.new(nombre, malla)
    obj.location = (a + b) / 2
    obj.data.materials.append(material(nombre, color))
    (coleccion or bpy.context.scene.collection).objects.link(obj)
    return obj


def pieza(nombre: str, partes: list, donde, giro: float = 0.0, coleccion=None, **props):
    """One object made of several simple shapes, each with its own color, so it can be recognized on camera. Each part
    is (shape, color, size, center[, rotation]): caja, a box (width, depth, height), cilindro, a cylinder
    (radius, height) or esfera, a sphere (radius)."""
    viejo = bpy.data.objects.get(nombre)
    if viejo:
        bpy.data.objects.remove(viejo, do_unlink=True)
    malla, bm, colores = bpy.data.meshes.new(nombre), bmesh.new(), []
    for forma, color, medidas, centro, *giro_parte in partes:
        m = Matrix.LocRotScale(centro, giro_parte[0] if giro_parte else Euler(), (1, 1, 1))
        if forma == "caja":
            hecho = bmesh.ops.create_cube(bm, size=1.0, matrix=m @ Matrix.Diagonal((*medidas, 1)))
        elif forma == "cilindro":
            hecho = bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=medidas[0], radius2=medidas[0],
                                          depth=medidas[1], matrix=m)
        else:
            hecho = bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=medidas[0], matrix=m)
        if color not in colores:
            colores.append(color)
        for cara in {f for v in hecho["verts"] for f in v.link_faces}:
            cara.material_index = colores.index(color)
    bm.to_mesh(malla)
    bm.free()
    for color in colores:
        malla.materials.append(material(f"{nombre} {color}", color))
    obj = bpy.data.objects.new(nombre, malla)
    obj.location, obj.rotation_euler = donde, (0, 0, giro)
    (coleccion or bpy.context.scene.collection).objects.link(obj)
    for k, v in props.items():
        obj[k] = v
    return obj


def mover_a(nombre: str, coleccion: str, nuevo: str | None = None, **props):
    obj = bpy.data.objects[nombre]
    if nuevo:
        obj.name = nuevo
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    bpy.data.collections[coleccion].objects.link(obj)
    for k, v in props.items():
        obj[k] = v
    return obj


def marca(nombre: str, pos, angulo: float, **props) -> None:
    obj = bpy.data.objects.get(nombre)
    if obj is not None and obj.type != "EMPTY":
        raise SystemExit(f"la marca «{nombre}» choca con el objeto «{nombre}»: en Blender los nombres son únicos")
    obj = obj or bpy.data.objects.new(nombre, None)
    if nombre not in bpy.data.collections["Marcas"].objects:
        bpy.data.collections["Marcas"].objects.link(obj)
    obj.empty_display_type, obj.empty_display_size = "SINGLE_ARROW", 0.3
    obj.location, obj.rotation_euler = pos, (0, 0, angulo)
    for k, v in props.items():
        obj[k] = v


def camara(nombre: str, lente: float, donde, hacia) -> None:
    cam = bpy.data.objects.get(nombre)
    if cam is not None and cam.type != "CAMERA":
        raise SystemExit(f"la cámara «{nombre}» choca con el objeto «{nombre}»: en Blender los nombres son únicos")
    cam = cam or bpy.data.objects.new(nombre, bpy.data.cameras.new(nombre))
    if nombre not in bpy.data.collections["Cámaras"].objects:
        bpy.data.collections["Cámaras"].objects.link(cam)
    cam.data.lens, cam.location = lente, donde
    cam.rotation_euler = (Vector(hacia) - Vector(donde)).to_track_quat("-Z", "Y").to_euler()


FONDO_EXTRA_GALERIA = 0.5   # meters: the previs gallery is 2 m deep and the deck chairs 1.7; without this there is no way past


def adelantar_galeria() -> None:
    """Pushes the glazed front of the gallery toward the hillside (−Y) and stretches its floor, ceiling and sides, so
    there is room to walk in front of the deck chairs."""
    bpy.context.view_layer.update()
    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        if o.name == "galería zócalo" or o.name.startswith(("montante galería", "travesaño galería")):
            o.location.y -= FONDO_EXTRA_GALERIA
        elif o.name in ("galería suelo", "galería techo") or o.name.startswith("galería lateral"):
            if o.data.users > 1:
                o.data = o.data.copy()
            mundo, local = o.matrix_world.copy(), o.matrix_world.inverted()
            for v in o.data.vertices:
                w = mundo @ v.co
                if w.y < -1.0:
                    w.y -= FONDO_EXTRA_GALERIA
                    v.co = local @ w


def _puntos(obj) -> list:
    bpy.context.view_layer.update()
    return [obj.matrix_world @ v.co for v in obj.data.vertices]


def encajar(obj, minimo, maximo) -> None:
    """Scales per axis and moves the mesh so its bounding box is exactly minimo..maximo (origin at its center)."""
    puntos = _puntos(obj)
    a = Vector([min(p[i] for p in puntos) for i in range(3)])
    b = Vector([max(p[i] for p in puntos) for i in range(3)])
    lo, hi = Vector(minimo), Vector(maximo)
    escala = Vector([(hi[i] - lo[i]) / max(b[i] - a[i], 1e-6) for i in range(3)])
    centro = (lo + hi) / 2
    m = Matrix.Translation(centro) @ Matrix.Diagonal((*escala, 1)) @ Matrix.Translation(-(a + b) / 2)
    obj.data.transform(m @ obj.matrix_world)
    obj.matrix_world = Matrix.Translation(centro)
    obj.data.transform(Matrix.Translation(-centro))


def orientar_respaldo(obj) -> None:
    """Rotates 180° in Z if the tall part (the back of a chair) ends up toward +Y: the back goes toward −Y."""
    puntos = _puntos(obj)
    z0, z1 = min(p.z for p in puntos), max(p.z for p in puntos)
    alto = [p for p in puntos if p.z > z0 + 0.75 * (z1 - z0)]
    centro_y = (min(p.y for p in puntos) + max(p.y for p in puntos)) / 2
    if sum(p.y for p in alto) / len(alto) > centro_y:
        c = sum(puntos, Vector()) / len(puntos)
        obj.data.transform(obj.matrix_world.inverted() @ Matrix.Translation(c) @ Matrix.Rotation(math.pi, 4, "Z")
                           @ Matrix.Translation(-c) @ obj.matrix_world)


def subir_asiento(obj, altura: float) -> None:
    """Scales in Z (from the floor) so the seat (the highest point of the front half, +Y) ends up at `altura`."""
    puntos = _puntos(obj)
    y0, y1 = min(p.y for p in puntos), max(p.y for p in puntos)
    asiento = max(p.z for p in puntos if p.y > (y0 + y1) / 2)
    suelo = min(p.z for p in puntos)
    k = (altura - suelo) / (asiento - suelo)
    obj.data.transform(obj.matrix_world.inverted() @ Matrix.Translation((0, 0, suelo)) @ Matrix.Diagonal((1, 1, k, 1))
                       @ Matrix.Translation((0, 0, -suelo)) @ obj.matrix_world)


def importar_polyhaven(asset: str, nombre: str, color: str, coleccion=None):
    """The Poly Haven model (cache of assets/polyhaven.py) joined into a single mesh, without transforms, with
    `color` as the Workbench color on all its materials."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "assets"))
    import polyhaven
    ruta = polyhaven.descargar(asset)
    with bpy.data.libraries.load(str(ruta), link=False) as (origen, destino):
        destino.objects = list(origen.objects)
    objetos = [o for o in destino.objects if o is not None]
    for o in objetos:                                   # all linked so the hierarchy gets evaluated (parent empties)
        (coleccion or bpy.context.scene.collection).objects.link(o)
    bpy.context.view_layer.update()
    mallas = [o for o in objetos if o.type == "MESH"]
    mundos = {o: o.matrix_world.copy() for o in mallas}
    for o in mallas:                                    # the world position is baked before removing the parents
        o.parent = None
        o.data = o.data.copy()
        o.data.transform(mundos[o])
        o.matrix_world = Matrix()
    for o in [o for o in objetos if o.type != "MESH"]:
        bpy.data.objects.remove(o, do_unlink=True)
    with bpy.context.temp_override(active_object=mallas[0], selected_editable_objects=mallas, object=mallas[0]):
        bpy.ops.object.join()
    obj = mallas[0]
    obj.name = nombre
    h = color.lstrip("#")
    for m in obj.data.materials:
        m.diffuse_color = tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (1.0,)
    return obj
