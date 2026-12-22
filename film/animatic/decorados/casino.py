"""Builds the Casino (private gentlemen's club) lounge (act II) on a clean copy of the previs: door, car, marks
and cameras.

Usage (from the animatic folder):
  Blender -b ../previz/casino.blend --python-exit-code 1 --python preparar_decorado.py -- Casino manana decorados/casino.blend
  Blender -b decorados/casino.blend --python-exit-code 1 --python decorados/casino.py
  Blender -b decorados/casino.blend --python-exit-code 1 --python exportar_decorado.py

Starting measurements (from the previs): 14 × 10 m lounge centered on the origin (ceiling at 5.5 m); wall-to-wall
picture window at the back (y 5); outside, the sidewalk (y 5..8), the road and the facade across the street
(y 15); the car parked in front (x −0.6..3.6, y 8.2..9.8), nose toward −X and the suitcase tied on the back
(x 3.6..4.0). Eight armchairs: 1 to 6 with their backs to the window, 7 and 8 on the sides facing the center.
Ballot box table in front, in the center (y −1.7..−0.7, top at 0.79).
"""

import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import CUERO, camara, caja, marca, mover_a  # noqa: E402

PARED = "#cfc2a8"


def asiento(nombre: str, butaca: str, angulo: float | None = None) -> None:
    """Mark for sitting in an armchair: 0.25 m in front of its center, facing where the armchair faces."""
    b = bpy.data.objects[butaca]
    if angulo is not None:
        b.rotation_euler.z = angulo
    a = b.rotation_euler.z
    marca(nombre, (b.location.x + 0.25 * math.sin(a), b.location.y - 0.25 * math.cos(a), 0.0), a, asiento=0.50)


def main() -> None:
    # Street door in the right wall (x 7), a 1.2 × 2.4 m opening centered on y 3.2
    bpy.data.objects.remove(bpy.data.objects["pared derecha"], do_unlink=True)
    caja("pared derecha frente", (7.0, -5.0, 0), (7.2, 2.6, 5.5), PARED)
    caja("pared derecha fondo", (7.0, 3.8, 0), (7.2, 5.0, 5.5), PARED)
    caja("dintel de la puerta", (7.0, 2.6, 2.4), (7.2, 3.8, 5.5), PARED)

    # In the previs, the car and the rows of counted balls were collections of one shot, hidden in render. The car is
    # seen throughout the act; the rows of balls stay hidden (they only exist after the count and the animatic does not
    # make things appear).
    bpy.data.collections["Plano 16 coche"].hide_render = False
    bpy.data.collections["Plano 16 coche"].name = "Coche"

    # The car, with the suitcase tied on the back, as a single movable object
    coche = bpy.data.objects.new("coche", None)
    bpy.data.collections["Objetos"].objects.link(coche)
    coche.location = (1.5, 9.0, 0.0)
    bpy.context.view_layer.update()
    # The previs cab is an opaque block that hides Carlos: it is replaced by a roof on four posts
    bpy.data.objects.remove(bpy.data.objects["coche cabina"], do_unlink=True)
    coleccion_coche = bpy.data.collections["Coche"]
    caja("coche techo", (0.1, 8.2, 1.72), (2.3, 9.8, 1.80), "#2b2b2e", coleccion_coche)
    for i, (x, y) in enumerate([(0.12, 8.22), (2.24, 8.22), (0.12, 9.74), (2.24, 9.74)]):
        caja(f"coche montante {i}", (x, y, 1.2), (x + 0.05, y + 0.05, 1.72), "#2b2b2e", coleccion_coche)
    for nombre in ("coche cuerpo", "coche techo", "coche montante 0", "coche montante 1", "coche montante 2",
                   "coche montante 3", "rueda", "rueda.001", "rueda.002", "rueda.003", "maleta atada"):
        bpy.context.view_layer.update()             # newly created pieces do not have their matrix_world yet
        pieza = bpy.data.objects[nombre]
        mundo = pieza.matrix_world.copy()
        pieza.parent = coche
        pieza.matrix_world = mundo

    # Objects for the vote and the reading
    mover_a("llavecita", "Objetos", "llave").location = (0.30, -1.55, 0.80)
    mover_a("bola negra cayendo", "Objetos", "bola-negra").location = (0.55, -1.35, 0.81)
    mover_a("periódico 4", "Objetos", "periodico-padre")
    for nombre in ("urna", "cuenco blancas", "cuenco negras"):
        mover_a(nombre, "Objetos", movil=False)
    caja("cartera", (-0.18, -0.05, -0.12), (0.18, 0.05, 0.12), CUERO, bpy.data.collections["Objetos"]).location = (5.0, -4.0, 1.0)

    # Seats: whoever sits faces where the armchair faces. Burgundórfero, facing the street; the Father, with his back to it.
    for i in range(1, 9):
        asiento(f"butaca-{i}", f"butaca {i}", math.radians(189) if i == 4 else None)

    # Marks: 0 = faces −Y; π = toward +Y (the picture window); π/2 = toward +X; −π/2 = toward −X
    marca("puerta", (6.95, 3.2, 0.0), -math.pi / 2, puerta=True)
    marca("ante-puerta", (5.6, 2.0, 0.0), -math.pi / 2 - 0.4)
    marca("mesa-pancracio", (0.0, -0.45, 0.0), 0.0)
    marca("botones-izq", (-1.15, -1.2, 0.0), math.pi / 2)
    marca("botones-der", (1.15, -1.2, 0.0), -math.pi / 2)
    marca("votar", (0.0, -2.05, 0.0), math.pi)
    for i, (x, y) in enumerate([(0.0, -2.7), (-0.5, -3.15), (-1.0, -3.55), (-1.5, -3.95), (-2.0, -4.3)], start=1):
        marca(f"fila-{i}", (x, y, 0.0), math.pi)
    marca("varas", (-5.9, -1.75, 0.0), -math.pi / 2)
    marca("ventanal", (0.6, 4.5, 0.0), math.pi)
    marca("mesa", (0.65, -1.0, 0.80), 0.0)
    marca("cuenco-negras", (-0.35, -1.45, 0.87), 0.0)
    marca("brazo-padre", (-0.85, 2.30, 0.62), 0.0)
    marca("suelo-urna", (0.75, -1.9, 0.02), 0.0)
    # Outside: Carlos's seat in the car (nose toward −X), the sidewalk and the street
    marca("asiento-coche", (0.55, 9.0, 0.0), -math.pi / 2, asiento=0.85)
    marca("fin-calle", (-16.0, 9.0, 0.0), -math.pi / 2)
    # The car arrives from the right (nose toward −X) and parks; Carlos is inside from the start
    marca("llegada-coche", (16.0, 9.0, 0.0), -math.pi / 2)
    marca("asiento-coche-llegada", (15.05, 9.0, 0.0), -math.pi / 2, asiento=0.85)
    marca("aparcamiento", (1.5, 9.0, 0.0), -math.pi / 2)
    marca("junto-padre", (-0.45, 2.45, 0.0), -math.pi / 2)  # standing by the Father's armchair (side table 2 is in front)
    marca("calle-izq", (-14.0, 6.5, 0.0), math.pi / 2, puerta=True)
    marca("calle-der", (14.0, 6.5, 0.0), -math.pi / 2, puerta=True)
    marca("junto-coche", (3.0, 6.6, 0.0), math.pi)
    marca("cristal", (4.6, 5.45, 0.0), 0.0)
    marca("acera-puerta", (6.0, 6.2, 0.0), -math.pi / 2)

    # Cameras
    camara("general", 24, (-6.6, -4.6, 2.8), (0.5, 1.5, 1.0))
    camara("hacia-ventanal", 35, (-0.5, 1.0, 1.5), (0.8, 9.0, 1.4))
    camara("calle", 40, (-4.5, 5.6, 1.6), (0.6, 9.0, 1.4))
    camara("desde-la-calle", 35, (2.0, 7.6, 1.5), (0.5, 4.0, 1.3))
    camara("hacia-urna", 35, (2.4, -3.4, 1.8), (0.0, -1.2, 1.0))
    camara("urna-cenital", 50, (0.0, -1.15, 2.3), (0.0, -1.2, 0.8))
    camara("padre", 50, (-1.0, 0.3, 1.3), (-1.2, 2.6, 1.05))
    camara("burgundorfero", 50, (0.9, 4.6, 1.35), (0.8, 2.85, 1.05))
    camara("socios", 35, (-2.4, 0.6, 1.5), (-4.2, 2.9, 1.0))
    camara("apartados", 35, (3.2, 0.5, 1.5), (4.9, 2.6, 1.0))
    camara("hacia-puerta", 35, (3.0, -0.5, 1.6), (7.0, 3.2, 1.2))
    camara("pancracio", 50, (0.5, -3.8, 1.6), (0.0, -0.45, 1.45))
    camara("fila", 35, (-3.0, -2.0, 1.6), (-0.5, -2.8, 1.2))
    bpy.context.scene.camera = bpy.data.objects["general"]

    for c in [c for c in bpy.data.collections if not c.all_objects and c.name not in ("Marcas", "Cámaras", "Objetos", "Luces")]:
        bpy.data.collections.remove(c)
    bpy.ops.wm.save_mainfile()
    print("casino montado")


if __name__ == "__main__":
    main()
