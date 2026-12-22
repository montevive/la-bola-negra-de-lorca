"""Builds the study set (I.2) on a clean copy of the previs: door, armchair, chair, marks and cameras.

Usage (from the animatic folder):
  Blender -b ../previz/casa-granada.blend --python-exit-code 1 --python preparar_decorado.py -- Despacho tarde decorados/despacho.blend
  Blender -b decorados/despacho.blend --python-exit-code 1 --python decorados/despacho.py
  Blender -b decorados/despacho.blend --python-exit-code 1 --python exportar_decorado.py

Starting measurements (from the previs): 5 × 5 m room centered on the origin; 2 × 1 m desk with the top at 0.80 m,
from x −0.7 to 1.3 and y 0.1 to 1.1; bookshelf at the back (y 2.1). This script moves the window to the +X wall and
the door to the −X wall, and puts the estate map and the barometer on the latter. The Father faces −Y; Carlos,
standing before the desk, faces +Y.
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import CUERO, MADERA_MESA, MADERA_OSCURA, camara, caja, marca, mover_a, pieza  # noqa: E402

ADELANTO = 0.6   # meters the desk, armchair and chair are moved forward relative to the previs
LATON, CAOBA, NEGRO = "#b08d3c", "#5b2418", "#1a1a1a"
VERTICAL = Euler((1.5708, 0, 0))   # a cylinder with its axis along local Y: the face of a wall clock


def main() -> None:
    escena = bpy.context.scene
    pared = "#d8cfc0"
    # Geography agreed in final production (2026-10-08): the window to the Father's left (+X), the door in the side
    # wall (−X) next to the corner behind Carlos and, on that same wall, the estate map and then the barometer, closer
    # to the desk. Carlos stays standing before the left half of the desk (−X).
    for n in ("pared delantera.001", "pared derecha", "pared izq antepecho", "pared izq dintel", "pared izq fondo",
              "pared izq frente", "plano de fincas", "barómetro", "timbre de mano", "tintero"):
        bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
    caja("pared delantera", (-2.5, -2.7, 0), (2.5, -2.5, 3.3), pared)
    # Window with blinds in the +X wall (opening y −0.6…0.6, z 0.9…2.5)
    caja("pared der antepecho", (2.5, -0.6, 0), (2.7, 0.6, 0.9), pared)
    caja("pared der dintel", (2.5, -0.6, 2.5), (2.7, 0.6, 3.3), pared)
    caja("pared der fondo", (2.5, 0.6, 0), (2.7, 2.5, 3.3), pared)
    caja("pared der frente", (2.5, -2.5, 0), (2.7, -0.6, 3.3), pared)
    for o in [o for o in bpy.data.objects if o.name.startswith("persiana ")]:
        o.location.x = 2.55
    # Door in the −X wall (opening y −2.2…−1.2, height 2.1), with the leaf open outward
    caja("pared izq fondo", (-2.7, -1.2, 0), (-2.5, 2.5, 3.3), pared)
    caja("pared izq frente", (-2.7, -2.5, 0), (-2.5, -2.2, 3.3), pared)
    caja("dintel de la puerta", (-2.7, -2.2, 2.1), (-2.5, -1.2, 3.3), pared)
    hoja = caja("hoja de la puerta", (-0.025, 0.0, 0.0), (0.025, 1.0, 2.1), MADERA_OSCURA)
    hoja.data.transform(Matrix.Translation((0, 0.5, 1.05)))          # hinge at the object origin
    hoja.location, hoja.rotation_euler = (-2.72, -2.2, 0.0), (0, 0, math.radians(80))
    # On the door wall, to Carlos's left and visible in the wide shot: the mahogany barometer (banjo type: mahogany
    # body, white dial with brass rim, needle and thermometer) and, beside it, the estate map.
    # The barometer is on the desk side (less walking for the Father); its origin is the center of the dial, where he
    # taps it, and it faces +X.
    pieza("barómetro", [
        ("caja", CAOBA, (0.24, 0.04, 0.80), (0, 0.0, 0.10)),
        ("cilindro", LATON, (0.13, 0.03), (0, -0.03, 0), VERTICAL),
        ("cilindro", "#efe8d6", (0.115, 0.01), (0, -0.05, 0), VERTICAL),
        ("caja", NEGRO, (0.012, 0.004, 0.10), (0.015, -0.057, 0.03), Euler((0, -0.5, 0))),
        ("caja", "#d8d4c8", (0.03, 0.01, 0.24), (0, -0.03, 0.33)),
        ("esfera", CAOBA, (0.045,), (0, 0, 0.53)),
    ], (-2.48, 0.35, 1.45), math.pi / 2, bpy.data.collections["Objetos"], movil=False)
    caja("plano de fincas", (-2.50, -1.05, 1.35), (-2.48, -0.05, 2.05), "#d9cfa8")
    caja("marco del plano", (-2.51, -1.08, 1.32), (-2.50, -0.02, 2.08), MADERA_OSCURA)
    for i, (y0, z0, y1, z1, color) in enumerate([(-0.97, 1.42, -0.63, 1.75, "#a9b47a"), (-0.59, 1.42, -0.13, 1.66, "#c9a86a"),
                                                  (-0.97, 1.79, -0.45, 1.98, "#b7a273"), (-0.41, 1.70, -0.13, 1.98, "#8fa36a")]):
        caja(f"finca {i}", (-2.479, y0, z0), (-2.475, y1, z1), color)
    # The afternoon sun now comes in through the +X window
    bpy.data.objects["Sol de la tarde despacho"].rotation_euler = (math.radians(60), 0, math.radians(90))

    # The desk moves forward 0.6 m (from y 0.1…1.1 to −0.5…0.5) so a camera fits behind the Father's armchair
    for n in ("mesa despacho", "cajonera", "cajonera.001", "carpeta de cuero"):
        bpy.data.objects[n].location.y -= ADELANTO
    # Objects named in the shot list; the inkwell, to the Father's left
    mover_a("carta boca abajo", "Objetos", "carta").location = (0.30, 0.0, 0.82)        # on the blotter
    mover_a("periódico", "Objetos").location = (0.0, 0.02, 0.82)
    # Hand bell (brass bell on a base; the origin, at the button) to the Father's right, and the double inkwell with
    # its pen to his left
    pieza("timbre", [
        ("cilindro", MADERA_OSCURA, (0.045, 0.015), (0, 0, -0.0525)),
        ("esfera", LATON, (0.04,), (0, 0, -0.045)),
        ("cilindro", LATON, (0.006, 0.02), (0, 0, -0.005)),
    ], (-0.2, 0.32, 0.86), 0.0, bpy.data.collections["Objetos"], movil=False)
    pieza("tintero", [
        ("caja", LATON, (0.24, 0.13, 0.02), (0, 0, 0.01)),
        ("cilindro", "#1d2433", (0.028, 0.05), (-0.06, 0.01, 0.045)),
        ("cilindro", "#1d2433", (0.028, 0.05), (0.06, 0.01, 0.045)),
        ("cilindro", LATON, (0.018, 0.015), (-0.06, 0.01, 0.0775)),
        ("cilindro", LATON, (0.018, 0.015), (0.06, 0.01, 0.0775)),
        ("caja", NEGRO, (0.17, 0.008, 0.008), (0, -0.05, 0.024), Euler((0, 0, 0.12))),
    ], (0.85, -0.05, 0.80), 0.0, bpy.data.collections["Despacho"])

    # The Father's armchair, tucked into the desk recess (center, x 0.30; the seat starts at the edge of the top,
    # y 0.5) so he can reach the letter, the bell and the inkwell without getting up,
    # facing −Y; a single piece: the mark falls inside its footprint and it does not block him on standing up
    # (it moves him aside)
    pieza("butaca", [
        ("caja", CUERO, (0.54, 0.54, 0.08), (0, 0, 0.44)),
        ("caja", CUERO, (0.54, 0.10, 0.62), (0, 0.27, 0.79)),
        ("caja", CUERO, (0.06, 0.54, 0.20), (0.26, 0, 0.58)),
        ("caja", CUERO, (0.06, 0.54, 0.20), (-0.26, 0, 0.58)),
        ("caja", MADERA_OSCURA, (0.44, 0.44, 0.40), (0, 0, 0.20)),
    ], (0.30, 0.80, 0.0))
    # Carlos's chair, in front of the desk and centered, facing +Y
    caja("silla asiento", (0.07, -1.28, 0.43), (0.53, -0.82, 0.47), MADERA_MESA)
    caja("silla respaldo", (0.07, -1.34, 0.47), (0.53, -1.28, 0.92), MADERA_MESA)
    for i, (x, y) in enumerate([(0.09, -1.30), (0.51, -1.30), (0.09, -0.84), (0.51, -0.84)]):
        caja(f"silla pata {i}", (x - 0.02, y - 0.02, 0), (x + 0.02, y + 0.02, 0.43), MADERA_MESA)

    # Marks: whoever arrives faces local −Y (angle 0 = toward −Y; π = toward +Y; π/2 = toward +X)
    marca("butaca-padre", (0.30, 0.60, 0.0), 0.0, asiento=0.48)
    marca("silla-carlos", (0.30, -0.80, 0.0), math.pi, asiento=0.47)
    marca("ante-mesa", (-0.45, -1.40, 0.0), math.pi)
    marca("un-paso", (-0.45, -0.95, 0.0), math.pi)
    marca("barometro", (-2.10, 0.35, 0.0), -math.pi / 2)
    marca("puerta", (-2.55, -1.70, 0.0), math.pi / 2, puerta=True)
    marca("mesa", (0.0, 0.35, 0.81), 0.0)

    # Cameras: the dialogue ones, on the same side of the Father–Carlos axis (Carlos always on the left, the Father
    # on the right), each from behind the other character, who shows from the back at the edge. None is named like a
    # mark: object names are unique in Blender.
    cabeza_padre, cabeza_carlos = (0.30, 0.85, 1.18), (-0.45, -1.40, 1.60)
    camara("general", 24, (1.6, -2.35, 1.8), (-1.0, 1.0, 1.0))
    camara("padre", 50, (-0.2, -2.35, 1.62), cabeza_padre)
    camara("padre-cerrado", 85, (-0.2, -2.35, 1.62), cabeza_padre)
    camara("carlos", 50, (0.85, 1.95, 1.38), cabeza_carlos)
    camara("carlos-cerrado", 85, (0.85, 1.95, 1.38), cabeza_carlos)
    # With the Father standing behind the desk: higher, so his head is not cut off
    cabeza_padre_de_pie = (0.30, 0.60, 1.58)
    camara("padre-de-pie", 50, (-0.2, -2.35, 1.7), cabeza_padre_de_pie)
    camara("padre-de-pie-cerrado", 85, (-0.2, -2.35, 1.7), cabeza_padre_de_pie)
    camara("carlos-de-pie", 50, (2.1, 1.4, 1.7), cabeza_carlos)
    camara("carlos-de-pie-cerrado", 85, (2.1, 1.4, 1.7), cabeza_carlos)
    camara("hacia-barometro", 35, (0.9, -0.2, 1.55), (-2.5, 0.35, 1.40))
    camara("hacia-puerta", 35, (1.3, 0.6, 1.5), (-2.0, -1.9, 1.15))
    camara("detalle-carta", 50, (0.30, -0.25, 1.75), (0.30, 0.0, 0.82))
    escena.camera = bpy.data.objects["general"]

    for c in [c for c in bpy.data.collections if not c.all_objects and c.name not in ("Marcas", "Cámaras", "Objetos", "Luces")]:
        bpy.data.collections.remove(c)
    bpy.ops.wm.save_mainfile()
    print("despacho montado")


if __name__ == "__main__":
    main()
