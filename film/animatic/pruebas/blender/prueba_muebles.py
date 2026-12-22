"""encajar, orientar_respaldo and subir_asiento with a synthetic two-part chair, and the boxes of our own furniture."""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "decorados"))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import comun  # noqa: E402
import muebles  # noqa: E402

for nombre in ("Marcas", "Cámaras", "Objetos", "Luces"):
    bpy.context.scene.collection.children.link(bpy.data.collections.new(nombre))
fallos = []


def comprobar(nombre, condicion):
    if not condicion:
        fallos.append(nombre)


def caja(o):
    bpy.context.view_layer.update()
    puntos = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return ([round(min(p[i] for p in puntos), 3) for i in range(3)], [round(max(p[i] for p in puntos), 3) for i in range(3)])


# Synthetic chair: seat at 0.50 and backrest toward +Y (the opposite of what we want), centimeter scale
silla = comun.pieza("silla", [("caja", "#806040", (40, 40, 4), (0, 0, 48)),
                              ("caja", "#806040", (40, 4, 50), (0, 18, 75))], (3, 3, 0))
comun.orientar_respaldo(silla)
comun.encajar(silla, (0.30, -1.36, 0.0), (0.75, -0.85, 0.92))
comun.subir_asiento(silla, 0.47)
minimo, maximo = caja(silla)
comprobar(f"la silla ocupa la caja en planta ({minimo}, {maximo})",
          minimo[:2] == [0.30, -1.36] and maximo[:2] == [0.75, -0.85] and minimo[2] == 0.0)
alto = [silla.matrix_world @ v.co for v in silla.data.vertices]
respaldo_y = sum(p.y for p in alto if p.z > 0.6) / max(1, len([p for p in alto if p.z > 0.6]))
comprobar(f"el respaldo queda hacia −Y ({respaldo_y:.2f})", respaldo_y < -1.2)
asiento = max(p.z for p in alto if p.y > -1.1)
comprobar(f"el asiento a 0,47 ({asiento:.3f})", abs(asiento - 0.47) < 0.005)

arca = muebles.arca("arca", (-1.7, 1.25), (-0.7, 1.75))
minimo, maximo = caja(arca)
comprobar(f"arca en su planta ({minimo}, {maximo})", minimo[0] == -1.7 and maximo[0] == -0.7
          and abs(minimo[1] - 1.25) <= 0.005 and maximo[1] <= 1.81 and maximo[2] < 1.2)   # the lock sticks out 3 mm
partes = [muebles.maleta_cuerpo("maleta", (0.85, -1.07, 0.64), 0.47),
          muebles.maleta_tapa_abierta("maleta tapa abierta", (0.85, -1.07, 0.64), 0.47),
          muebles.maleta_tapa_bajada("maleta tapa bajada", (0.85, -1.07, 0.64), 0.47),
          muebles.maleta_correas_colgando("maleta correas colgando", (0.85, -1.07, 0.64), 0.47),
          muebles.maleta_correas_abrochadas("maleta correas abrochadas", (0.85, -1.07, 0.64), 0.47)]
maleta = partes[0]
comprobar("las piezas conservan el origen", all(tuple(round(c, 3) for c in p.location) == (0.85, -1.07, 0.64) for p in partes))
bpy.context.view_layer.update()
fondo = min((maleta.matrix_world @ v.co).z for v in maleta.data.vertices)
comprobar(f"la maleta apoya en las sillas (fondo a {fondo:.3f})", abs(fondo - 0.472) < 0.004)
from mathutils import Vector as _V  # noqa: E402
from mathutils.bvhtree import BVHTree as _B  # noqa: E402
_arbol = _B.FromPolygons([maleta.matrix_world @ v.co for v in maleta.data.vertices], [list(f.vertices) for f in maleta.data.polygons])
_choque = _arbol.ray_cast(_V((0.85, -1.015, 0.66)), _V((0, 0, -1)))[0]
comprobar(f"el cuerpo es hueco: desde dentro, el primer choque hacia abajo es el fondo ({_choque})",
          _choque is not None and abs(_choque.z - 0.487) < 0.002)
tapa = partes[2]
comprobar("la tapa bajada queda sobre la ropa (≈ 0,80)", abs(max((tapa.matrix_world @ v.co).z for v in tapa.data.vertices) - 0.81) < 0.03)
from mathutils.bvhtree import BVHTree  # noqa: E402


def arbol(o):
    bpy.context.view_layer.update()
    return BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [list(f.vertices) for f in o.data.polygons])


for i, x in enumerate((0.30, 0.95)):
    for parte, lo, hi in (("respaldo", (x, -1.36, 0.47), (x + 0.45, -1.255, 1.00)),
                          ("asiento", (x, -1.30, 0.43), (x + 0.45, -0.85, 0.47))):
        silla = arbol(comun.caja(f"{parte} {i}", lo, hi, "#806040"))
        for p in partes:
            comprobar(f"«{p.name}» no atraviesa el {parte} {i}", not arbol(p).overlap(silla))
cubo = muebles.cubo("cubo", (1.08, -0.32), (1.32, -0.08), 0.28)
comprobar(f"cubo en su caja {caja(cubo)}", caja(cubo) == ([1.08, -0.32, 0.0], [1.32, -0.08, 0.28]))
manta = muebles.pano("manta", (-0.02, 0.38), (2.02, 1.22), 0.82, 0.30, "#6e6250")
minimo, maximo = caja(manta)
comprobar(f"la manta no se sale de la mesa ({minimo}, {maximo})", minimo[:2] == [-0.02, 0.38] and maximo[:2] == [2.02, 1.22])
luz = muebles.bombilla("bombilla", (0.2, 0.6), 3.2, 2.36, energia=60.0)
comprobar("la bombilla da luz", luz.type == "LIGHT" and luz.data.energy == 60.0)
comprobar("la bombilla no tapa su propia luz (está dentro del vidrio)", not bpy.data.objects["bombilla"].visible_shadow)

if fallos:
    print("FALLOS:\n  " + "\n  ".join(fallos))
    sys.exit(1)
print("muebles correctos")
