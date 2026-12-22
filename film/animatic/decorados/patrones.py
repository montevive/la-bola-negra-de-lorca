"""Cloth patterns for the I.3 garments: flat meshes of real cloth (in XY, z = 0, right side toward +z), with real
measurements, which are folded (doblado.py) or simulated in the scene (telas_escena.py). Pieces that are not
cloth (band collar, placket, buttons, fringe, monogram) are children bound with Surface Deform, so they follow
the cloth whoever folds it. The "agarre" (grip) vertex group is where it is held with one hand; "agarre.L" and
"agarre.R", with both. Runs inside Blender.
"""

import math
from pathlib import Path

import bmesh
import bpy

from comun import pieza
from ropa import material_tela

PASO = 0.015                # mesh step: at 2 cm, the folds came out knife-edged (like paper)
BLANCO, BOTON, HILO, LANA_GRIS = "#ffffff", "#f7f4ec", "#e6dcc3", "#8a8478"


def _rejilla(nombre: str, dentro, x0: float, x1: float, y0: float, y1: float, paso: float = PASO, coleccion=None):
    """Quad mesh with the cells whose center satisfies dentro(x, y)."""
    bm, verts = bmesh.new(), {}
    nx, ny = int(round((x1 - x0) / paso)), int(round((y1 - y0) / paso))

    def vert(i, j):
        if (i, j) not in verts:
            verts[(i, j)] = bm.verts.new((x0 + i * paso, y0 + j * paso, 0.0))
        return verts[(i, j)]
    for i in range(nx):
        for j in range(ny):
            if dentro(x0 + (i + 0.5) * paso, y0 + (j + 0.5) * paso):
                bm.faces.new([vert(i, j), vert(i + 1, j), vert(i + 1, j + 1), vert(i, j + 1)])
    malla = bpy.data.meshes.new(nombre)
    bm.to_mesh(malla)
    bm.free()
    malla.shade_smooth()
    obj = bpy.data.objects.new(nombre, malla)
    (coleccion or bpy.context.scene.collection).objects.link(obj)
    return obj


def _alisar_borde(obj, pasadas: int = 4) -> None:
    """Slanted outlines of the grid come out as stair steps (whole cells); a few smoothing passes over the edge
    vertices, in the plane, leave them straight or curved, like the edge of cut cloth (corners get slightly
    rounded)."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    borde = {v: [e.other_vert(v) for e in v.link_edges if e.is_boundary] for v in bm.verts if v.is_boundary}
    for _ in range(pasadas):
        nuevas = {v: (v.co.xy * 0.5 + (vs[0].co.xy + vs[1].co.xy) * 0.25) for v, vs in borde.items() if len(vs) == 2}
        for v, xy in nuevas.items():
            v.co.x, v.co.y = xy
    bm.to_mesh(obj.data)
    bm.free()


def _agarre(obj, condicion) -> None:
    g = obj.vertex_groups.new(name="agarre")
    g.add([v.index for v in obj.data.vertices if condicion(v.co.x, v.co.y)], 1.0, "REPLACE")


def _agarres_de_manos(obj, x: float, y: float, radio: float = 0.06) -> None:
    """"agarre.L" and "agarre.R": where both hands hold it (x > 0 is the left of whoever has it in front)."""
    for lado, signo in (("L", 1), ("R", -1)):
        g = obj.vertex_groups.new(name=f"agarre.{lado}")
        g.add([v.index for v in obj.data.vertices if (v.co.x - signo * x) ** 2 + (v.co.y - y) ** 2 < radio ** 2], 1.0, "REPLACE")


def _tela(obj, textura: str, tinte: str, grosor: float = 0.0015) -> None:
    obj.data.materials.append(material_tela(f"tela {textura} {tinte}", textura, tinte))
    obj.modifiers.new("grosor", "SOLIDIFY").thickness = grosor


def _pegar(hija, tela, sufijo: str) -> None:
    """Child of the cloth with a bound Surface Deform: it follows the cloth when it is folded or simulated."""
    hija.name = f"{tela.name} {sufijo}"
    hija.parent = tela
    sd = hija.modifiers.new("pegada", "SURFACE_DEFORM")
    sd.target = tela
    with bpy.context.temp_override(object=hija, active_object=hija):
        bpy.ops.object.surfacedeform_bind(modifier="pegada")


def _malla(nombre: str, construir, coleccion=None):
    m = bpy.data.meshes.new(nombre)
    bm = bmesh.new()
    construir(bm)
    bm.to_mesh(m)
    bm.free()
    m.shade_smooth()
    obj = bpy.data.objects.new(nombre, m)
    (coleccion or bpy.context.scene.collection).objects.link(obj)
    return obj


# Gentleman's shirt, laid out: collar at the top (y = 0), body toward −y, sleeves to the sides
CUERPO, LARGO, MANGA, SISA, PUNO = 0.28, 0.78, 0.58, 0.22, 0.12


def _camisa_dentro(x: float, y: float, cuerpo=CUERPO, largo=LARGO, manga=MANGA) -> bool:
    """Front and back in one layer; the neckline is not cut out: inside the collar you see the cloth of the back."""
    if abs(x) <= cuerpo and -largo <= y <= -0.01:
        return True
    t = (abs(x) - cuerpo) / manga
    if 0 <= t <= 1:
        arriba = -0.03 - 0.06 * t                          # the sleeve droops a little
        return arriba - (SISA - (SISA - PUNO) * t) <= y <= arriba
    return False


def camisa(nombre, coleccion=None, textura="stretch_poplin", tinte=BLANCO):
    obj = _rejilla(nombre, _camisa_dentro, -(CUERPO + MANGA), CUERPO + MANGA, -LARGO, 0.0, coleccion=coleccion)
    _alisar_borde(obj)
    _agarre(obj, lambda x, y: abs(x) < 0.12 and y > -0.10)      # by the collar and the shoulders
    _agarres_de_manos(obj, 0.15, -0.03)                          # by the shoulders, with both hands
    _tela(obj, textura, tinte)

    def cuello(bm):
        """Closed band around the neckline (behind at y ≈ 0, in front at the first button) and, on top, the collar fold,
        which comes down and outward and ends in two points in front."""
        cy, ax, ay, n = -0.05, 0.085, 0.055, 26
        angulos = [math.radians(-82 + 344 * k / n) for k in range(n + 1)]       # open in front
        def anillo(escala, z, pico=0.0):
            puntos = []
            for k, a in enumerate(angulos):
                extremo = max(0.0, 1 - min(k, n - k) / 3)                         # the last three on each side
                x, y = ax * escala * math.cos(a), cy + ay * escala * math.sin(a) - pico * extremo
                puntos.append(bm.verts.new((x, y, z)))
            return puntos
        abajo, arriba = anillo(1.0, 0.002), anillo(1.04, 0.032)
        vuelta_arriba, vuelta_fuera = anillo(1.06, 0.035), anillo(1.38, 0.007, pico=0.035)
        for a, b in ((abajo, arriba), (vuelta_arriba, vuelta_fuera)):
            for i in range(n):
                bm.faces.new([a[i], a[i + 1], b[i + 1], b[i]])
    c = _malla(f"{nombre} cuello", cuello, coleccion)
    _tela(c, textura, tinte, 0.002)
    _pegar(c, obj, "cuello")
    t = pieza(f"{nombre} tapeta", [("caja", BLANCO, (0.026, LARGO - 0.105, 0.002), (0, -0.105 - (LARGO - 0.105) / 2, 0.0025))],
              (0, 0, 0), coleccion=coleccion)
    t.data.materials[0] = material_tela(f"tela {textura} {tinte}", textura, tinte)
    _pegar(t, obj, "tapeta")
    b = pieza(f"{nombre} botones", [("cilindro", BOTON, (0.0055, 0.002), (0, -0.14 - k * 0.11, 0.0045)) for k in range(6)],
              (0, 0, 0), coleccion=coleccion)
    _pegar(b, obj, "botones")
    return obj


def jersey(nombre, coleccion=None, tinte="#7b7d80", cuello_alto=False):
    obj = _rejilla(nombre, lambda x, y: _camisa_dentro(x, y, cuerpo=0.30, largo=0.66, manga=0.52),
                   -0.82, 0.82, -0.66, 0.0, coleccion=coleccion)
    _alisar_borde(obj)
    _agarre(obj, lambda x, y: abs(x) < 0.14 and y > -0.10)
    _tela(obj, "knitted_fleece", tinte, 0.004)
    alto = 0.045 if cuello_alto else 0.018                  # the turtleneck, folded down (double), as it is stored

    def cuello(bm):
        anillo = [(0.10 * math.cos(2 * math.pi * k / 28), -0.045 + 0.055 * math.sin(2 * math.pi * k / 28)) for k in range(28)]
        abajo = [bm.verts.new((x, y, 0.003)) for x, y in anillo]
        abierto = 1.0 if cuello_alto else 1.12                       # the ribbing of the crew neck flares out
        arriba = [bm.verts.new((x * abierto, -0.045 + (y + 0.045) * abierto, 0.003 + alto)) for x, y in anillo]
        for i in range(len(anillo)):
            j = (i + 1) % len(anillo)
            bm.faces.new([abajo[i], abajo[j], arriba[j], arriba[i]])
    c = _malla(f"{nombre} cuello", cuello, coleccion)
    _tela(c, "knitted_fleece", tinte, 0.005)
    _pegar(c, obj, "cuello")
    return obj


def bufanda(nombre, coleccion=None, tinte=LANA_GRIS):
    obj = _rejilla(nombre, lambda x, y: True, -0.70, 0.70, -0.10, 0.10, coleccion=coleccion)
    _agarre(obj, lambda x, y: abs(x) < 0.05)
    _tela(obj, "knitted_fleece", tinte, 0.004)
    flecos = pieza(f"{nombre} flecos", [("caja", tinte, (0.05 + 0.012 * ((k * 7) % 3), 0.004, 0.003),
                                         (lado * (0.725 + 0.006 * ((k * 7) % 3)), -0.091 + k * 0.014, 0.0))
                                        for lado in (-1, 1) for k in range(14)], (0, 0, 0), coleccion=coleccion)
    flecos.data.materials[0] = material_tela(f"tela knitted_fleece {tinte}", "knitted_fleece", tinte)
    _pegar(flecos, obj, "flecos")
    return obj


def sabana(nombre, coleccion=None):
    obj = _rejilla(nombre, lambda x, y: True, -1.20, 1.20, -0.80, 0.80, paso=0.04, coleccion=coleccion)
    _agarre(obj, lambda x, y: x > 1.1 and y > 0.7)
    _tela(obj, "rough_linen", BLANCO, 0.0012)
    curva = bpy.data.curves.new(f"{nombre} monograma", "FONT")
    curva.body, curva.size, curva.space_character, curva.extrude = "JM", 0.09, 0.55, 0.0008
    fuente = next((f for f in ("/System/Library/Fonts/Supplemental/Georgia Italic.ttf",
                               "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf") if Path(f).exists()), None)
    if fuente:
        curva.font = bpy.data.fonts.load(fuente, check_existing=True)
    texto = bpy.data.objects.new("monograma tmp", curva)
    (coleccion or bpy.context.scene.collection).objects.link(texto)
    bpy.context.view_layer.update()
    malla = bpy.data.meshes.new_from_object(texto.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(texto, do_unlink=True)
    mono = bpy.data.objects.new(f"{nombre} monograma", malla)
    (coleccion or bpy.context.scene.collection).objects.link(mono)
    mono.data.transform(__import__("mathutils").Matrix.Translation((0.95, 0.60, 0.0015)))
    mono.data.materials.append(material_tela(f"hilo {HILO}", "rough_linen", HILO))
    _pegar(mono, obj, "monograma")
    return obj


def calcetin(nombre, coleccion=None, tinte="#5d5650"):
    """Knit sock: the leg (24 cm) and the foot (12 cm) at an angle, as a flattened cloth tube (two layers, 8 mm)."""
    def tubo(bm):
        r, n = 0.042, 12
        anillos = []
        puntos = [(0.0, -i * 0.02) for i in range(13)] + [(0.02 * i, -0.24) for i in range(1, 7)]
        for k, (px, py) in enumerate(puntos):
            pie = k >= 13
            anillo = []
            for j in range(n):
                a = 2 * math.pi * j / n
                if pie:
                    anillo.append(bm.verts.new((px, py + r * math.cos(a), r * 0.1 * math.sin(a) + r * 0.1)))
                else:
                    anillo.append(bm.verts.new((px + r * math.cos(a), py, r * 0.1 * math.sin(a) + r * 0.1)))
            anillos.append(anillo)
        for a, b in zip(anillos, anillos[1:]):
            for j in range(n):
                bm.faces.new([a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]])
    obj = _malla(nombre, tubo, coleccion)
    _agarre(obj, lambda x, y: y > -0.01)
    obj.data.materials.append(material_tela(f"tela knitted_fleece {tinte}", "knitted_fleece", tinte))
    return obj
