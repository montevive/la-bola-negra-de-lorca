"""Builds the exterior of don Andrés's house, at night (III.2), on a clean copy of "Sierra noche".

Usage (from the animatic folder):
  Blender -b ../previz/sierra.blend --python-exit-code 1 --python preparar_decorado.py -- "Sierra noche" noche decorados/exterior-noche.blend
  Blender -b decorados/exterior-noche.blend --python-exit-code 1 --python decorados/exterior-noche.py
  Blender -b decorados/exterior-noche.blend --python-exit-code 1 --python exportar_decorado.py

Starting measurements (from the previs): the house (x −5..5, y 0..6) with the glazed gallery in front (y −2..0)
in the dark; above, the small window (x −2, z 4.15..5.05) in the facade; on the left, the shed and the
clothesline (x −7.5..−2.5, y −5.5, at 1.75 m) with the frozen shirts; the hillside drops toward −Y. Carlos goes
out through the side door of the gallery (x 5).
"""

import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import MADERA_OSCURA, adelantar_galeria, camara, caja, marca  # noqa: E402


def main() -> None:
    for o in [o for o in bpy.data.objects if o.name.startswith(("esquíes", "hoja C en la mano", "camisa en la mano"))]:
        bpy.data.objects.remove(o, do_unlink=True)
    adelantar_galeria()                     # the same gallery as by day: 2.5 m deep
    caja("puerta de la galería", (4.94, -1.5, 0.0), (4.98, -0.5, 2.1), MADERA_OSCURA)

    # Marks. The small window is a raised "door": whoever enters through it is at 3.2 m (their head at the window).
    marca("puerta-galeria", (5.05, -1.0, 0.0), math.pi / 2, puerta=True)
    marca("ante-cuerda", (-4.5, -5.0, 0.0), 0.0)
    marca("junto-cuerda", (-3.0, -4.4, 0.0), math.pi)
    marca("ventanita", (-2.0, 0.95, 3.2), 0.0, puerta=True)
    marca("lo-oscuro", (-2.0, -16.0, 0.0), math.pi, puerta=True)
    marca("nieve-entra", (-12.0, -9.0, 0.0), math.pi / 2, puerta=True)
    marca("camino", (-2.0, -11.0, 0.0), 0.0)
    marca("fachada", (-2.0, 0.0, 1.5), 0.0)
    marca("lejos", (-2.0, -20.0, 2.0), 0.0)

    camara("general", 28, (6.0, -9.0, 2.5), (-2.0, -3.0, 1.5))
    camara("hacia-cuerda", 40, (-2.0, -7.5, 1.5), (-4.5, -5.2, 1.4))
    camara("carlos-noche", 50, (-1.5, -7.0, 1.4), (-3.0, -4.4, 1.6))
    # The long shot for the sentence: from the hillside, facing Carlos as he looks into the distance, the house behind
    camara("frase", 40, (-0.6, -7.6, 1.5), (-3.0, -4.4, 1.45))     # past the end of the clothesline: the shirts do not block the view
    camara("hacia-ventanita", 50, (-3.5, -5.1, 1.3), (-2.0, 0.0, 4.6))      # from behind Carlos, low angle (between the clothesline and him)
    camara("desde-ventanita", 40, (-2.0, -0.3, 5.0), (-3.0, -4.4, 1.4))     # above the gallery roof
    camara("hacia-ladera", 35, (-1.0, -3.0, 1.8), (-1.5, -15.0, 1.0))
    bpy.context.scene.camera = bpy.data.objects["general"]

    for c in [c for c in bpy.data.collections if not c.all_objects and c.name not in ("Marcas", "Cámaras", "Objetos", "Luces")]:
        bpy.data.collections.remove(c)
    bpy.ops.wm.save_mainfile()
    print("exterior de noche montado")


if __name__ == "__main__":
    main()
