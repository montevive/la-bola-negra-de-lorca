"""Builds the sitting room set (I.1) on a clean copy of the previs: door, piano bench, side table, marks and cameras.

Usage (from the animatic folder):
  Blender -b ../previz/casa-granada.blend --python-exit-code 1 --python preparar_decorado.py -- Gabinete tarde decorados/gabinete.blend
  Blender -b decorados/gabinete.blend --python-exit-code 1 --python decorados/gabinete.py
  Blender -b decorados/gabinete.blend --python-exit-code 1 --python exportar_decorado.py

Starting measurements (from the previs): 6 × 5 m room centered on the origin (x −3..3, y −2.5..2.5, ceiling at
3.6 m); divan against the back wall (x −1.4..0.6, seat at 0.47, front at y 1.15); piano at the back right
(x 0.75..2.25); wall clock at the back (x −0.4); balcony in the right wall (x 3, y −0.7..0.7) with slatted blind.
Several loose pieces (round table, side table, vase, basket, hat, orange blossom) were left at the origin and are
placed here.
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import MADERA_OSCURA, camara, caja, marca, mover_a, pieza  # noqa: E402

PARED, TAPIZADO = "#d9cbb5", "#7a5c48"
NOGAL, CAOBA, MARFIL, NEGRO, LATON = "#5a3a24", "#5b2418", "#f2ead8", "#1a1a1a", "#b08d3c"
PAJA, MIMBRE, VERDE, BLANCO, PORCELANA, GRANATE = "#d8c08a", "#a8834f", "#4e6b3a", "#f7f5ee", "#dde6ec", "#6e2a22"
TERCIOPELO, BOTON = "#7a1f2b", "#4a0f18"
VERTICAL = Euler((math.pi / 2, 0, 0))   # cylinder with its axis along Y: the clock face, toward the room


def piezas() -> None:
    """Everything touched or named in the shot list, made of pieces recognizable on camera (in the previs they were
    boxes): the piano with keyboard and raised lid, the bench, the wall clock with face and pendulum, the round table
    with the vase, the side table with the book, the hat chair, the straw hat, the basket and the orange blossom
    sprigs."""
    for n in ("diván asiento", "diván respaldo", "diván brazo", "piano", "reloj", "reloj esfera", "silla asiento", "silla respaldo", "mesa redonda", "velador libro",
              "búcaro", "cesto", "sombrero", "azahar", "libro", *(f"azahar {i}" for i in range(1, 6))):
        o = bpy.data.objects.get(n)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)
    objetos = bpy.data.collections["Objetos"]

    # Period divan (a chaise longue), not a sofa: a single high end with a bolster on the left, where Carlos sits;
    # the back slopes down diagonally and leaves the right section open; walnut frame and turned legs; garnet velvet
    # with buttons. Same footprint as the previs one (x −1.4..0.6, y 1.15..1.95; seat at 0.47)
    caida = 0.15                                    # radians the back drops toward the right
    botones = [("esfera", BOTON, (0.014,), (x, 0.28, 0.72 - (x + 0.35) * math.tan(caida) + dz))
               for x in (-0.8, -0.5, -0.2, 0.1) for dz in (-0.08, 0.08)]
    pieza("meridiana", [   # not "diván" (divan): that is the name of a mark
        ("caja", NOGAL, (2.04, 0.80, 0.12), (0, 0, 0.30)),
        ("caja", TERCIOPELO, (2.0, 0.76, 0.11), (0, -0.01, 0.415)),
        *[("cilindro", NOGAL, (0.03, 0.24), (x, y, 0.12)) for x in (-0.95, 0.0, 0.95) for y in (-0.35, 0.35)],
        *[("esfera", NOGAL, (0.04,), (x, y, 0.03)) for x in (-0.95, 0.0, 0.95) for y in (-0.35, 0.35)],
        ("caja", TERCIOPELO, (0.10, 0.78, 0.36), (-0.97, 0, 0.60)),
        ("cilindro", TERCIOPELO, (0.12, 0.80), (-0.93, 0, 0.80), VERTICAL),
        ("cilindro", NOGAL, (0.125, 0.02), (-0.93, -0.40, 0.80), VERTICAL),
        ("cilindro", NOGAL, (0.125, 0.02), (-0.93, 0.40, 0.80), VERTICAL),
        ("caja", TERCIOPELO, (1.3, 0.10, 0.38), (-0.35, 0.34, 0.72), Euler((0, caida, 0))),
        ("caja", NOGAL, (1.32, 0.05, 0.04), (-0.35 + 0.19 * math.sin(caida), 0.34, 0.72 + 0.19 * math.cos(caida)),
         Euler((0, caida, 0))),
        *botones,
    ], (-0.40, 1.55, 0.0))

    # Upright piano against the back wall (x 0.75..2.25, y 1.9..2.5), keyboard toward the room (−Y)
    negras = [("caja", NEGRO, (0.012, 0.09, 0.014), (-0.58 + 0.048 * i, -0.37, 0.752)) for i in range(25) if i % 7 not in (2, 6)]
    pieza("piano", [
        ("caja", NOGAL, (1.5, 0.6, 1.3), (0, 0, 0.65)),
        ("caja", CAOBA, (1.54, 0.64, 0.03), (0, 0, 1.315)),
        ("caja", NOGAL, (1.36, 0.24, 0.05), (0, -0.40, 0.70)),
        ("caja", MARFIL, (1.24, 0.16, 0.02), (0, -0.42, 0.735)),
        *negras,
        ("caja", CAOBA, (1.24, 0.03, 0.18), (0, -0.31, 0.84)),
        ("caja", CAOBA, (1.0, 0.02, 0.30), (0, -0.31, 1.07)),
        ("cilindro", NOGAL, (0.03, 0.68), (-0.62, -0.46, 0.34)),
        ("cilindro", NOGAL, (0.03, 0.68), (0.62, -0.46, 0.34)),
        ("cilindro", LATON, (0.02, 0.10), (-0.56, -0.33, 1.05)),
        ("cilindro", LATON, (0.02, 0.10), (0.56, -0.33, 1.05)),
    ], (1.5, 2.2, 0.0))
    pieza("banqueta", [
        ("caja", TAPIZADO, (0.46, 0.35, 0.07), (0, 0, 0.435)),
        *[("cilindro", NOGAL, (0.02, 0.40), (x, y, 0.20)) for x in (-0.2, 0.2) for y in (-0.14, 0.14)],
    ], (1.5, 1.205, 0.0))

    # Wall clock above the divan ("Dan las tres y luego las cuatro": it strikes three, then four): mahogany case,
    # white face with the hands at three, and below it the pendulum window
    pieza("reloj", [
        ("caja", CAOBA, (0.44, 0.15, 1.1), (0, 0, 0)),
        ("caja", CAOBA, (0.52, 0.17, 0.08), (0, 0, 0.59)),
        ("cilindro", LATON, (0.175, 0.015), (0, -0.078, 0.15), VERTICAL),
        ("cilindro", MARFIL, (0.16, 0.02), (0, -0.085, 0.15), VERTICAL),
        ("caja", NEGRO, (0.012, 0.006, 0.12), (0, -0.098, 0.20)),
        ("caja", NEGRO, (0.09, 0.006, 0.014), (0.045, -0.098, 0.15)),
        ("caja", "#2a1a14", (0.28, 0.01, 0.50), (0, -0.077, -0.25)),
        ("caja", LATON, (0.01, 0.006, 0.34), (0, -0.085, -0.20)),
        ("cilindro", LATON, (0.06, 0.012), (0, -0.088, -0.38), VERTICAL),
    ], (-0.4, 2.42, 2.3), coleccion=objetos, movil=False)

    # Round pedestal table (where the Sister puts the orange blossom in the vase) and the book side table, by the divan
    pieza("mesa redonda", [
        ("cilindro", NOGAL, (0.45, 0.04), (0, 0, 0.72)),
        ("cilindro", NOGAL, (0.05, 0.64), (0, 0, 0.38)),
        ("cilindro", NOGAL, (0.25, 0.04), (0, 0, 0.04)),
    ], (0.6, -0.4, 0.0))
    pieza("búcaro", [
        ("cilindro", PORCELANA, (0.05, 0.02), (0, 0, -0.14)),
        ("esfera", PORCELANA, (0.07,), (0, 0, -0.07)),
        ("cilindro", PORCELANA, (0.035, 0.12), (0, 0, 0.02)),
    ], (0.6, -0.4, 0.89), coleccion=objetos, movil=False)
    pieza("velador libro", [
        ("cilindro", NOGAL, (0.30, 0.03), (0, 0, 0.585)),
        ("cilindro", NOGAL, (0.04, 0.54), (0, 0, 0.30)),
        ("cilindro", NOGAL, (0.18, 0.03), (0, 0, 0.03)),
    ], (-1.95, 1.3, 0.0))
    pieza("libro", [
        ("caja", GRANATE, (0.16, 0.23, 0.04), (0, 0, 0)),
        ("caja", MARFIL, (0.15, 0.22, 0.03), (0.008, 0, 0)),
    ], (-1.95, 1.3, 0.63), coleccion=objetos)

    # Chair by the balcony, back to the wall (+X): the Sister leaves the hat there; the basket is on the seat
    pieza("silla", [
        ("caja", NOGAL, (0.44, 0.44, 0.05), (0, 0, 0.45)),
        ("caja", NOGAL, (0.04, 0.44, 0.06), (0.2, 0, 1.02)),
        *[("cilindro", NOGAL, (0.012, 0.52), (0.2, y, 0.73)) for y in (-0.15, -0.05, 0.05, 0.15)],
        *[("cilindro", NOGAL, (0.02, 0.45), (x, y, 0.225)) for x in (-0.19, 0.19) for y in (-0.19, 0.19)],
        ("cilindro", NOGAL, (0.02, 0.57), (0.2, -0.2, 0.75)),
        ("cilindro", NOGAL, (0.02, 0.57), (0.2, 0.2, 0.75)),
    ], (2.4, -1.0, 0.0))
    pieza("sombrero", [
        ("cilindro", PAJA, (0.19, 0.012), (0, 0, 0)),
        ("cilindro", PAJA, (0.095, 0.085), (0, 0, 0.045)),
        ("cilindro", NEGRO, (0.097, 0.025), (0, 0, 0.02)),
    ], (2.4, -1.0, 0.80), coleccion=objetos)
    pieza("cesto", [
        ("cilindro", MIMBRE, (0.16, 0.14), (0, 0, 0)),
        ("caja", MIMBRE, (0.015, 0.015, 0.16), (-0.15, 0, 0.15)),
        ("caja", MIMBRE, (0.015, 0.015, 0.16), (0.15, 0, 0.15)),
        ("caja", MIMBRE, (0.31, 0.015, 0.015), (0, 0, 0.23)),
    ], (2.4, -1.0, 0.62), coleccion=objetos)
    ramas = [("cilindro", VERDE, (0.006, 0.32), (dx, 0, 0.16), Euler((0, a, 0))) for dx, a in ((-0.03, -0.25), (0, 0), (0.03, 0.25))]
    flores = [("esfera", BLANCO, (0.018,), (dx + 0.03 * k * (1 if dx >= 0 else -1), 0.02 * (k % 2), 0.22 + 0.04 * k))
              for dx in (-0.07, 0.0, 0.07) for k in range(3)]
    hojas = [("esfera", VERDE, (0.022,), (dx, -0.02, 0.14)) for dx in (-0.05, 0.02, 0.06)]
    pieza("azahar", [*ramas, *flores, *hojas], (2.45, -1.0, 0.78), coleccion=objetos)


def colocar(nombre: str, pos, coleccion: str | None = None, nuevo: str | None = None, **props):
    obj = mover_a(nombre, coleccion, nuevo, **props) if coleccion else bpy.data.objects[nombre]
    obj.location = pos
    return obj


def main() -> None:
    # Loose previs furniture, in its place
    colocar("mesa redonda", (0.6, -0.4, 0.37))
    colocar("velador libro", (-1.95, 1.3, 0.30), nuevo="velador")
    colocar("libro cerrado", (-1.95, 1.3, 0.63), "Objetos", "libro")
    colocar("búcaro", (0.6, -0.4, 0.89), "Objetos", movil=False)
    colocar("cesto", (2.4, -1.0, 0.62), "Objetos")
    colocar("sombrero de paja", (2.4, -1.0, 0.80), "Objetos", "sombrero")
    colocar("azahar 0", (2.45, -1.0, 0.78), "Objetos", "azahar")
    for i in range(1, 6):
        obj = bpy.data.objects.get(f"azahar {i}")
        if obj:
            obj.parent = bpy.data.objects["azahar"]
            obj.location = (0.03 * i - 0.08, 0.02 * (i % 3), 0.0)
    colocar("reloj esfera", (-0.4, 2.36, 2.45))
    mover_a("reloj caja", "Objetos", "reloj", movil=False)

    # Door in the left wall (x −3), a 1.0 × 2.2 m opening centered on y −1.2; leaf open outward
    bpy.data.objects.remove(bpy.data.objects["pared izquierda"], do_unlink=True)
    caja("pared izquierda fondo", (-3.2, -0.7, 0), (-3.0, 2.5, 3.6), PARED)
    caja("pared izquierda frente", (-3.2, -2.5, 0), (-3.0, -1.7, 3.6), PARED)
    caja("dintel de la puerta", (-3.2, -1.7, 2.2), (-3.0, -0.7, 3.6), PARED)
    hoja = caja("hoja de la puerta", (0.0, -0.025, 0.0), (1.0, 0.025, 2.2), MADERA_OSCURA)
    hoja.data.transform(__import__("mathutils").Matrix.Translation((0.5, 0, 1.1)))   # hinge at the origin
    # Hinges at the y −1.7 end (the wide camera end), as in the approved frames: seen from the wide shot, the handle
    # is on the right (the director, 2026-10-09)
    hoja.location, hoja.rotation_euler = (-3.22, -1.7, 0.0), (0, 0, math.radians(100))

    # Piano bench (behind the "piano" mark: the hips move back on sitting) and hat chair (the previs one)
    piezas()

    # Marks: whoever arrives faces local −Y (0 = toward −Y; π = toward +Y; π/2 = toward +X; −π/2 = toward −X)
    marca("diván", (-0.40, 1.10, 0.0), 0.0, asiento=0.47)
    marca("diván-izq", (-1.05, 1.10, 0.0), 0.0, asiento=0.47)
    marca("balcón", (2.55, 0.0, 0.0), math.pi / 2)
    marca("calle", (5.0, 0.0, 1.0), math.pi / 2)
    marca("puerta-izq", (-2.95, -1.2, 0.0), math.pi / 2, puerta=True)
    marca("ante-puerta", (-2.2, -1.2, 0.0), -math.pi / 2)
    marca("ante-piano", (1.50, 1.45, 0.0), math.pi, asiento=0.47)    # on sitting, the hips move 0.25 m back
    # The Sister stays on the side of the door she comes in through, between the door and the table, facing Carlos
    # (the director, 2026-10-09); before, she was on the other side of the table
    marca("centro", (-1.35, -0.55, 0.0), 2.96)          # facing Carlos, on the divan
    marca("junto-mesa", (0.05, -1.0, 0.0), 2.4)                # front corner of the table, on the door side and facing it
    # (no chair: the hat and basket go there); from the wide shot it does not block Carlos (~20° of separation)
    marca("junto-silla", (2.0, -0.6, 0.0), math.pi / 2 + 0.4)
    marca("mesa", (0.65, -0.35, 0.80), 0.0)
    # hat and basket on the table, clear of the vase (center): the hat toward the door and the wide camera,
    # the basket on the other side of the vase, as in the approved frames (the director, 2026-10-09)
    marca("mesa-sombrero", (0.38, -0.60, 0.80), 0.0)
    marca("mesa-cesto", (0.85, -0.30, 0.80), 0.0)
    marca("sobre-silla", (2.4, -1.0, 0.50), 0.0)
    marca("sobre-velador", (-1.95, 1.3, 0.62), 0.0)

    # Cameras. The dialogue ones, all on the same side of the Carlos (divan) – Sister (center) axis, the door side
    # Carlos sits on the left side of the divan (mark "diván-izq", x −1.05), not in the middle
    cabeza_carlos_sentado, cabeza_hermana = (-1.05, 1.35, 1.15), (-1.35, -0.55, 1.48)
    # At eye level and with a 26 mm lens: at 2 m high with 24 mm, looking down, the room looked like a dollhouse
    # and the characters like video game figures (the director, 2026-10-08)
    camara("general", 26, (2.7, -2.2, 1.6), (-1.1, 0.8, 1.1))
    camara("carlos", 40, (-0.95, -1.4, 1.3), cabeza_carlos_sentado)          # her shoulder peeks in from the left
    camara("carlos-cerrado", 85, (-0.95, -1.4, 1.3), cabeza_carlos_sentado)
    camara("hermana", 40, (-0.55, 0.85, 1.45), cabeza_hermana)               # next to Carlos; the door in the background
    camara("hermana-cerrado", 85, (-0.55, 0.85, 1.45), cabeza_hermana)
    camara("hacia-balcon", 35, (0.6, 1.4, 1.65), (3.0, -0.1, 1.35))
    camara("hacia-puerta", 35, (-0.5, 0.6, 1.6), (-3.0, -1.2, 1.2))          # without the Sister (at "centro") in front
    # The Sister, seated at the piano with her back to the room: from the side, from her left (the door side, like
    # the others), to see her face when she turns to talk to Carlos
    camara("hacia-piano", 40, (0.1, 0.7, 1.35), (1.5, 1.3, 1.1))
    camara("hacia-reloj", 50, (-0.2, -0.8, 1.6), (-0.4, 2.4, 2.3))
    camara("manos-carlos", 50, (-0.75, 0.55, 1.05), (-1.05, 1.05, 0.62))
    bpy.context.scene.camera = bpy.data.objects["general"]

    for c in [c for c in bpy.data.collections if not c.all_objects and c.name not in ("Marcas", "Cámaras", "Objetos", "Luces")]:
        bpy.data.collections.remove(c)
    bpy.ops.wm.save_mainfile()
    print("gabinete montado")


if __name__ == "__main__":
    main()
