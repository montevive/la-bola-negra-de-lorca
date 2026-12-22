"""The light in the ironing room is the one in the stage direction: «Una bombilla sin tulipa. Domingo, de noche.» A
single warm light hung over the work table; the light bounces off the whitewash (EEVEE raytracing) and there is no
artificial ambient light."""

import sys
from pathlib import Path

import bpy

bpy.ops.wm.open_mainfile(filepath=str(Path(__file__).resolve().parents[2] / "decorados" / "plancha.blend"))
escena = bpy.context.scene
fallos = []


def comprobar(nombre, condicion):
    if not condicion:
        fallos.append(nombre)


luces = [o for o in escena.objects if o.type == "LIGHT"]
comprobar(f"una sola luz ({[o.name for o in luces]})", len(luces) == 1)
if luces:
    luz = luces[0]
    x, y, z = luz.location
    comprobar(f"colgada sobre la mesa ({x:.2f}, {y:.2f}, {z:.2f})", 0.0 <= x <= 2.0 and 0.4 <= y <= 1.2 and 2.0 <= z <= 2.4)
    r, g, b = luz.data.color
    comprobar(f"cálida, de incandescente antigua ({r:.2f}, {g:.2f}, {b:.2f})", r == 1.0 and 0.55 <= g <= 0.75 and b <= 0.45)
    comprobar(f"potencia de bombilla, no de foco ({luz.data.energy} W)", 20 <= luz.data.energy <= 300)
    comprobar("sombras duras de fuente pequeña", luz.data.shadow_soft_size <= 0.05)
comprobar("la luz rebota (raytracing de EEVEE)", escena.eevee.use_raytracing)
fondo = next(n for n in escena.world.node_tree.nodes if n.type == "BACKGROUND")
comprobar(f"sin ambiente artificial (fuerza {fondo.inputs['Strength'].default_value})", fondo.inputs["Strength"].default_value <= 0.02)

if fallos:
    print("FALLOS:\n  " + "\n  ".join(fallos))
    sys.exit(1)
print("luz correcta")
