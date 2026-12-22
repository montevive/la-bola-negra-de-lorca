"""The items picked up in I.3, at their real size (runs inside Blender): scissors, brown kraft paper closed and
open with mothballs, dried orange blossom sprigs. (The clothes that are picked up, socks and scarf, come from
cloth patterns: doblado.py.)"""

import math
import random

import bpy
from mathutils import Euler

from comun import pieza
from ropa import suavizar_tela

ACERO, ACERO_OSCURO = "#9aa0a6", "#3c3f42"
PAPEL, ALCANFOR = "#a8865a", "#f4f2ea"
TALLO, HOJA, FLOR = "#6b5a3e", "#8a7d55", "#d8c9a0"


def tijeras(nombre, donde, coleccion=None):
    """17 cm sewing scissors: two crossed blades, the screw and the two finger rings."""
    partes = [("caja", ACERO, (0.10, 0.010, 0.003), (0.035, 0.004, 0.0015), Euler((0, 0, math.radians(6)))),
              ("caja", ACERO, (0.10, 0.010, 0.003), (0.035, -0.004, 0.0045), Euler((0, 0, math.radians(-6)))),
              ("cilindro", ACERO_OSCURO, (0.004, 0.008), (-0.012, 0, 0.003))]
    for lado in (1, -1):
        partes += [("cilindro", ACERO, (0.016, 0.004), (-0.045, lado * 0.016, 0.002)),
                   ("cilindro", "#2e2b28", (0.010, 0.0045), (-0.045, lado * 0.016, 0.002))]     # the hole of the ring
    return pieza(nombre, partes, donde, coleccion=coleccion)


def _papel(nombre, partes, donde, coleccion, arrugas):
    obj = pieza(nombre, partes, donde, coleccion=coleccion)
    suavizar_tela(obj, arrugas)
    for m in obj.data.materials:
        if m.name.endswith(PAPEL) and m.node_tree:
            bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            bsdf.inputs["Roughness"].default_value = 0.9
    return obj


def papel_cerrado(nombre, donde, coleccion=None):
    return _papel(nombre, [("caja", PAPEL, (0.13, 0.09, 0.04), (0, 0, 0.02))], donde, coleccion, arrugas=0.006)


def papel_abierto(nombre, donde, coleccion=None, semilla=1):
    """The unfolded paper (28 × 22 cm, edges raised) with 25 mothballs in the center."""
    rnd = random.Random(semilla)
    partes = [("caja", PAPEL, (0.28, 0.22, 0.004), (0, 0, 0.002))]
    for lado in (1, -1):
        partes.append(("caja", PAPEL, (0.28, 0.04, 0.004), (0, lado * 0.12, 0.012), Euler((math.radians(25 * lado), 0, 0))))
    for _ in range(25):
        partes.append(("esfera", ALCANFOR, (0.0075,), (rnd.uniform(-0.05, 0.05), rnd.uniform(-0.04, 0.04),
                                                        0.0115 + rnd.choice((0, 0, 0.012)))))
    return _papel(nombre, partes, donde, coleccion, arrugas=0.003)


def azahar(nombre, donde, coleccion=None, semilla=2):
    """Four dried orange blossom sprigs (25 cm) on the floor: broken stems, dry leaves and straw-colored flowers."""
    rnd, partes = random.Random(semilla), []
    for r in range(4):
        x, y, ang = -0.12, (r - 1.5) * 0.04, rnd.uniform(-0.25, 0.25)
        for s in range(5):
            largo = 0.05
            cx, cy = x + math.cos(ang) * largo / 2, y + math.sin(ang) * largo / 2
            partes.append(("caja", TALLO, (largo, 0.004, 0.004), (cx, cy, 0.003), Euler((0, 0, ang))))
            partes.append(("cilindro", HOJA, (0.009, 0.0015), (cx + rnd.uniform(-0.01, 0.01), cy + 0.01, 0.006),
                           Euler((rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), 0))))
            if s >= 3:
                for _ in range(3):
                    partes.append(("esfera", FLOR, (0.004,), (cx + rnd.uniform(-0.01, 0.01), cy + rnd.uniform(-0.01, 0.01), 0.006)))
            x, y, ang = x + math.cos(ang) * largo, y + math.sin(ang) * largo, ang + rnd.uniform(-0.3, 0.3)
    return pieza(nombre, partes, donde, coleccion=coleccion)








