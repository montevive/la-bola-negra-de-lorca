"""Builds the glazed gallery of don Andrés's house (III.1 and III.3) on a clean copy of "Sierra día".

Usage (from the animatic folder):
  Blender -b ../previz/sierra.blend --python-exit-code 1 --python preparar_decorado.py -- "Sierra día" dia decorados/galeria.blend
  Blender -b decorados/galeria.blend --python-exit-code 1 --python decorados/galeria.py
  Blender -b decorados/galeria.blend --python-exit-code 1 --python exportar_decorado.py

Starting measurements (from the previs): 10 × 2 m gallery (10 × 2.5 here) in front of the house (x −5..5,
y −2..0, ceiling at 2.8 m), with the glazed front at y −2 facing the hillside (−Y); the house behind (y 0..6).
Three deck chairs facing the glass (x −3, −1.5 and 0; the third is Carlos's), the pine table on the right
(x 2..3.2, y −1.25..−0.55, top at 0.78) and the three temperature sheets on the house wall (E, L, C). Outside,
the clothesline (y −5.5) and the shed on the left.
Two lights: "dia" (III.1) and "mucha-luz" (III.3).
"""

import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import MADERA_MESA, MADERA_OSCURA, adelantar_galeria, camara, caja, marca, mover_a  # noqa: E402

BLANCO, PAPEL = "#f2f0ea", "#e8e2d0"


def main() -> None:
    # Remove what belonged to the trailer shots: loose skis, the sheet and shirt "in hand", and the hung-out
    # shirts (in III.1 the clothesline is empty until the end, and in III.3 too)
    for o in [o for o in bpy.data.objects if o.name.startswith(("esquíes", "hoja C en la mano", "camisa en la mano"))]:
        bpy.data.objects.remove(o, do_unlink=True)
    if "Camisas tendidas" in bpy.data.collections:
        for o in list(bpy.data.collections["Camisas tendidas"].objects):
            bpy.data.objects.remove(o, do_unlink=True)

    adelantar_galeria()                     # 2.5 m deep: the glazed front moves to y −2.5

    # Second light: "mucha luz" (bright light, III.3), the same sun, stronger
    dia = bpy.data.collections["dia"]
    mucha = bpy.data.collections.new("mucha-luz")
    bpy.data.collections["Luces"].children.link(mucha)
    for luz in list(dia.objects):
        copia = luz.copy()
        copia.data = luz.data.copy()
        copia.data.energy = luz.data.energy * 1.8
        copia.name = f"{luz.name} fuerte"
        mucha.objects.link(copia)

    # Table chairs, doors (to the house and to the hillside) and objects
    for x in (2.3, 2.9):
        caja(f"silla {x} asiento", (x - 0.22, -0.47, 0.43), (x + 0.22, -0.03, 0.47), MADERA_MESA)
        caja(f"silla {x} respaldo", (x - 0.22, -0.03, 0.47), (x + 0.22, 0.0, 0.95), MADERA_MESA)
    caja("puerta de la casa", (3.45, -0.02, 0.0), (4.35, 0.0, 2.1), MADERA_OSCURA)
    caja("puerta de la galería", (4.94, -1.5, 0.0), (4.98, -0.5, 2.1), MADERA_OSCURA)
    objetos = bpy.data.collections["Objetos"]
    mover_a("cesto de ropa", "Objetos", "cesto").location = (5.0, 3.0, 0.5)          # the Old Woman brings it
    mover_a("hoja C", "Objetos", "hoja-C")
    mover_a("manta 3", "Objetos", "manta-C")
    caja("termometro", (-0.06, -0.005, -0.005), (0.06, 0.005, 0.005), BLANCO, objetos).location = (-3.0, -1.0, 0.9)
    caja("camisa-C", (-0.15, -0.12, -0.02), (0.15, 0.12, 0.02), BLANCO, objetos).location = (5.0, 3.2, 0.6)
    caja("carta", (-0.08, -0.05, -0.002), (0.08, 0.05, 0.002), PAPEL, objetos).location = (5.0, 3.4, 0.6)
    caja("pliego", (-0.11, -0.15, -0.002), (0.11, 0.15, 0.002), PAPEL, objetos).location = (2.75, -0.95, 0.79)
    caja("pluma", (-0.005, -0.07, -0.005), (0.005, 0.07, 0.005), "#202020", objetos).location = (2.35, -0.85, 0.80)

    # Marks (with names different from the objects: names are unique in Blender)
    # 0 = faces −Y (the glass); π = toward +Y (the house); π/2 = toward +X; −π/2 = toward −X
    for letra, x in (("E", -3.0), ("L", -1.5), ("C", 0.0)):
        marca(f"tumbona-{letra}", (x, -1.20, 0.0), 0.0, asiento=0.45)
    marca("silla-L", (2.3, -0.50, 0.0), 0.0, asiento=0.47)
    marca("silla-C", (2.9, -0.50, 0.0), 0.0, asiento=0.47)
    # By the sheets: E and C fall behind deck chairs 2 and 3, so they are read standing beside them, facing the sheet
    for letra, x, hoja_x in (("E", -0.95, -1.2), ("L", -0.6, -0.6), ("C", 0.55, 0.0)):
        marca(f"ante-hoja-{letra}", (x, -0.45, 0.0), math.atan2(hoja_x - x, -(-0.03 + 0.45)))
    marca("cristales", (-1.5, -2.20, 0.0), 0.0)
    marca("cristales-C", (0.6, -2.20, 0.0), 0.0)
    marca("puerta-casa", (3.9, -0.05, 0.0), 0.0, puerta=True)
    marca("ante-casa", (3.4, -1.0, 0.0), -math.pi / 2 - 0.3)
    marca("puerta-galeria", (4.95, -1.0, 0.0), -math.pi / 2, puerta=True)
    marca("esqui-izq", (-11.2, -3.0, 0.0), math.pi / 2, puerta=True)   # outside the shed (x −10.5..−7.5)
    marca("esqui-der", (9.0, -4.0, 0.0), -math.pi / 2, puerta=True)
    marca("golpe-cristal", (-1.5, -2.95, 0.0), math.pi)
    marca("ante-cuerda", (-5.0, -5.05, 0.0), 0.0)
    marca("mesa", (2.6, -0.90, 0.79), 0.0)
    marca("sobre-manta-E", (-3.0, -1.15, 0.50), 0.0)
    marca("sobre-manta-C", (0.0, -1.15, 0.50), 0.0)
    marca("pared-C", (0.0, -0.04, 1.55), 0.0)

    # Cameras: inside the gallery, facing the characters head-on (they face the glass, toward −Y)
    camara("general", 24, (4.6, -1.85, 2.2), (-2.0, -0.8, 0.8))
    camara("tumbonas", 35, (-4.6, -1.85, 1.5), (-1.5, -0.9, 0.8))
    camara("enrique", 40, (-1.6, -1.85, 1.3), (-3.0, -0.85, 0.9))
    camara("lorenzo", 40, (1.5, -1.85, 1.35), (2.3, -0.25, 1.15))
    camara("carlos-cristales", 50, (-1.2, -3.9, 1.6), (-1.5, -2.2, 1.6))
    camara("hacia-cristales", 28, (1.0, -0.4, 1.6), (-2.0, -4.0, 1.4))
    camara("hojas", 35, (-0.6, -1.6, 1.5), (-0.6, 0.0, 1.55))
    camara("anciana", 35, (1.0, -1.6, 1.5), (3.6, -0.4, 1.4))
    camara("hacia-cuerda", 35, (-3.5, -1.8, 1.6), (-5.0, -5.5, 1.2))
    bpy.context.scene.camera = bpy.data.objects["general"]

    for c in [c for c in bpy.data.collections if not c.all_objects and c.name not in ("Marcas", "Cámaras", "Objetos", "Luces")]:
        bpy.data.collections.remove(c)
    bpy.ops.wm.save_mainfile()
    print("galería montada")


if __name__ == "__main__":
    main()
