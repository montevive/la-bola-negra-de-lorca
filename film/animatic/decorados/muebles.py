"""The ironing room furniture that Poly Haven does not have, with real measurements and simple materials (runs
inside Blender). Each one fills the floor footprint of the piece it replaces."""

import math

import bmesh
import bpy
from mathutils import Euler

from comun import material, pieza

NOGAL, NOGAL_OSCURO, HIERRO = "#4a3020", "#3a2418", "#2e2c2a"
CUERO, CUERO_OSCURO, LATON = "#6b3d22", "#4e2a17", "#b08d45"
CINC, PORCELANA = "#8a8f94", "#f4f1e8"
INCANDESCENTE = (1.0, 0.64, 0.36)      # 1930s filament bulb, about 2,500 K


def arca(nombre: str, minimo, maximo, alto: float = 0.60, coleccion=None):
    """Walnut chest with legs, molding, hardware and the lid open backward (resting almost upright)."""
    (x0, y0), (x1, y1) = minimo, maximo
    an, fo = x1 - x0, y1 - y0
    p, g = 0.03, 0.06                                   # board thickness, leg height
    partes = [("caja", NOGAL, (an, fo, 0.03), (0, 0, g + 0.015)),                       # bottom
              ("caja", NOGAL, (an, p, alto - g), (0, -fo / 2 + p / 2, g + (alto - g) / 2)),
              ("caja", NOGAL, (an, p, alto - g), (0, fo / 2 - p / 2, g + (alto - g) / 2)),
              ("caja", NOGAL, (p, fo, alto - g), (-an / 2 + p / 2, 0, g + (alto - g) / 2)),
              ("caja", NOGAL, (p, fo, alto - g), (an / 2 - p / 2, 0, g + (alto - g) / 2)),
              ("caja", NOGAL_OSCURO, (an, p, 0.04), (0, -fo / 2 + p / 2, alto - 0.02)),          # molding
              ("caja", HIERRO, (0.08, 0.005, 0.10), (0, -fo / 2 - 0.003, alto - 0.08))]         # lock
    for sx in (-1, 1):
        for sy in (-1, 1):
            partes.append(("caja", NOGAL_OSCURO, (0.07, 0.07, g), (sx * (an / 2 - 0.05), sy * (fo / 2 - 0.05), g / 2)))
    abierta = math.radians(100)                         # the lid rotates 100° on the rear hinge
    tapa_largo = fo
    centro_tapa = (0, fo / 2 + math.cos(abierta) * tapa_largo / 2 + 0.015, alto + math.sin(abierta) * tapa_largo / 2)
    partes.append(("caja", NOGAL, (an, tapa_largo, 0.03), centro_tapa, Euler((abierta, 0, 0))))
    for sx in (-1, 1):
        partes.append(("caja", HIERRO, (0.04, 0.02, 0.10), (sx * an / 3, fo / 2 + 0.01, alto - 0.03)))   # hinges
    return pieza(nombre, partes, ((x0 + x1) / 2, (y0 + y1) / 2, 0.0), coleccion=coleccion)


MALETA = {"an": 0.85, "fo": 0.46, "alto": 0.20, "y": 0.055, "pared": 0.015, "tapa": 0.45}


def _z(origen, base):
    return base + 0.002 - origen[2]                    # suitcase floor, relative to the origin


def maleta_cuerpo(nombre, origen, base, coleccion=None):
    """The body of the leather suitcase, hollow (bottom and four walls), on the two chairs; the origin is that of the
    previs suitcase (the shot list names it). It sits 5.5 cm forward so it does not go into the chair backs."""
    m, z = MALETA, _z(origen, base)
    an, fo, al, y, p = m["an"], m["fo"], m["alto"], m["y"], m["pared"]
    partes = [("caja", CUERO, (an, fo, p), (0, y, z + p / 2)),
              ("caja", CUERO, (an, p, al), (0, y - fo / 2 + p / 2, z + al / 2)),
              ("caja", CUERO, (an, p, al), (0, y + fo / 2 - p / 2, z + al / 2)),
              ("caja", CUERO, (p, fo, al), (-an / 2 + p / 2, y, z + al / 2)),
              ("caja", CUERO, (p, fo, al), (an / 2 - p / 2, y, z + al / 2)),
              ("caja", CUERO_OSCURO, (0.14, 0.03, 0.03), (0, y + fo / 2 + 0.01, z + al - 0.03))]          # handle
    return pieza(nombre, partes, origen, coleccion=coleccion, movil=False)


def maleta_tapa_abierta(nombre, origen, base, coleccion=None):
    m, z = MALETA, _z(origen, base)
    return pieza(nombre, [("caja", CUERO, (m["an"], 0.03, m["tapa"]), (0, m["y"] - m["fo"] / 2 + 0.015, z + m["alto"] + m["tapa"] / 2))],
                 origen, coleccion=coleccion)


def maleta_tapa_bajada(nombre, origen, base, coleccion=None):
    """The lid on the clothes, which stick out: it rests at about 0.80 m, slightly tilted; the suitcase won't close."""
    m = MALETA
    centro_z = 0.795 - origen[2]
    return pieza(nombre, [("caja", CUERO, (m["an"], m["fo"], 0.03), (0, m["y"], centro_z), Euler((math.radians(-3), 0, 0)))],
                 origen, coleccion=coleccion)


def maleta_correas_colgando(nombre, origen, base, coleccion=None):
    m, z = MALETA, _z(origen, base)
    partes = []
    for sx in (-1, 1):
        x = sx * m["an"] / 4
        partes += [("caja", CUERO_OSCURO, (0.035, 0.005, 0.30), (x, m["y"] + m["fo"] / 2 + 0.004, z + m["alto"] - 0.15)),
                   ("caja", LATON, (0.045, 0.01, 0.04), (x, m["y"] + m["fo"] / 2 + 0.008, z + m["alto"] - 0.28))]
    return pieza(nombre, partes, origen, coleccion=coleccion)


def maleta_correas_abrochadas(nombre, origen, base, coleccion=None):
    """The two straps go over the lid and down the front to the buckles, fastened."""
    m, z = MALETA, _z(origen, base)
    techo = 0.795 - origen[2] + 0.017
    frente = m["y"] + m["fo"] / 2 + 0.004
    partes = []
    for sx in (-1, 1):
        x = sx * m["an"] / 4
        partes += [("caja", CUERO_OSCURO, (0.035, m["fo"] + 0.01, 0.004), (x, m["y"], techo)),
                   ("caja", CUERO_OSCURO, (0.035, 0.005, techo - (z + m["alto"] - 0.06)), (x, frente, (techo + z + m["alto"] - 0.06) / 2)),
                   ("caja", LATON, (0.045, 0.01, 0.04), (x, frente + 0.004, z + m["alto"] - 0.06))]
    return pieza(nombre, partes, origen, coleccion=coleccion)


def cubo(nombre: str, minimo, maximo, alto: float, coleccion=None):
    """Empty zinc bucket: body, rolled rim and bottom."""
    (x0, y0), (x1, y1) = minimo, maximo
    r = min(x1 - x0, y1 - y0) / 2
    partes = [("cilindro", CINC, (r * 0.92, alto - 0.015), (0, 0, (alto - 0.015) / 2)),
              ("cilindro", "#a3a8ad", (r, 0.015), (0, 0, alto - 0.0075)),
              ("cilindro", "#6f7378", (r * 0.85, 0.01), (0, 0, 0.005))]
    return pieza(nombre, partes, ((x0 + x1) / 2, (y0 + y1) / 2, 0.0), coleccion=coleccion)


def interruptor(nombre: str, origen, coleccion=None):
    """1930s porcelain switch on the left wall (faces +X), with its lever."""
    girado = Euler((0, math.radians(90), 0))
    partes = [("cilindro", PORCELANA, (0.04, 0.025), (0, 0, 0), girado),
              ("cilindro", "#2a2522", (0.008, 0.03), (0.02, 0, 0.008), Euler((0, math.radians(60), 0)))]
    return pieza(nombre, partes, origen, coleccion=coleccion, movil=False)


def bombilla(nombre: str, xy, techo: float, z: float, energia: float, coleccion=None):
    """Bare bulb hanging on a cord from the ceiling, with its warm light. Returns the light."""
    largo = techo - (z + 0.05)
    cuerpo = pieza(nombre, [("cilindro", "#1b1b1b", (0.004, largo), (0, 0, z + 0.05 + largo / 2)),
                            ("cilindro", "#3b3631", (0.018, 0.05), (0, 0, z + 0.03)),
                            ("esfera", "#fff1c9", (0.033,), (0, 0, z - 0.02))], (xy[0], xy[1], 0.0), coleccion=coleccion)
    vidrio = material(f"{nombre} #fff1c9", "#fff1c9")
    bsdf = next(n for n in vidrio.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (*INCANDESCENTE, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 8.0
    datos = bpy.data.lights.new(f"Luz de la {nombre}", "POINT")
    datos.energy, datos.color, datos.shadow_soft_size = energia, INCANDESCENTE, 0.03
    luz = bpy.data.objects.new(f"Luz de la {nombre}", datos)
    luz.location = (xy[0], xy[1], z - 0.02)
    cuerpo.visible_shadow = False        # the light is inside the glass: if the glass cast a shadow, it would block it entirely
    return luz


def pano(nombre: str, minimo, maximo, z: float, caida: float, color: str, coleccion=None):
    """A blanket thrown over a table: the top at height z and the four sides dropping `caida` meters, with a wavy
    hem. It stays within `minimo`..`maximo` in plan (the waves go in height, not outward)."""
    (x0, y0), (x1, y1) = minimo, maximo
    malla = bpy.data.meshes.new(nombre)
    bm = bmesh.new()
    arriba = [bm.verts.new((x, y, z)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    bm.faces.new(arriba)
    for (xa, ya), (xb, yb) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        n = max(2, int(math.hypot(xb - xa, yb - ya) / 0.05))
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            pa = (xa + (xb - xa) * t0, ya + (yb - ya) * t0)
            pb = (xa + (xb - xa) * t1, ya + (yb - ya) * t1)
            ola0 = caida * (1 + 0.12 * math.sin(t0 * 17.0 + xa * 3))
            ola1 = caida * (1 + 0.12 * math.sin(t1 * 17.0 + xa * 3))
            bm.faces.new([bm.verts.new((*pa, z)), bm.verts.new((*pb, z)), bm.verts.new((*pb, z - ola1)),
                          bm.verts.new((*pa, z - ola0))])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(malla)
    bm.free()
    obj = bpy.data.objects.new(nombre, malla)
    obj.data.materials.append(material(nombre, color))
    (coleccion or bpy.context.scene.collection).objects.link(obj)
    return obj
