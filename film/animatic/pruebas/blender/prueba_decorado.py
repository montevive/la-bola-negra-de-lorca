"""The test set is exported with its marks, cameras, objects, lights and obstacles, and its floor plan is drawn."""

import json
import math
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy  # noqa: E402

import decorado_prueba  # noqa: E402
import exportar_decorado  # noqa: E402

decorado_prueba.crear()
d = exportar_decorado.datos("prueba")
fallos = []
if set(d["marcas"]) != {"butaca", "ante-mesa", "puerta", "mesa"}:
    fallos.append(f"marcas: {sorted(d['marcas'])}")
if d["marcas"]["butaca"]["asiento"] != 0.48 or not d["marcas"]["puerta"]["puerta"]:
    fallos.append("propiedades de las marcas")
if abs(math.cos(d["marcas"]["ante-mesa"]["angulo"]) + 1) > 1e-6:          # π or −π: the same angle
    fallos.append(f"ángulo de ante-mesa: {d['marcas']['ante-mesa']['angulo']}")
if list(d["camaras"]) != ["general"] or list(d["objetos"]) != ["carta"] or d["luces"] != ["tarde"]:
    fallos.append(f"cámaras/objetos/luces: {d['camaras']} {d['objetos']} {d['luces']}")
if d["objetos"]["carta"]["pos"] != [0.0, 0.5, 0.79]:
    fallos.append(f"posición de la carta: {d['objetos']['carta']['pos']}")
if [o["nombre"] for o in d["obstaculos"]] != ["mesa camilla"]:
    fallos.append(f"obstáculos: {[o['nombre'] for o in d['obstaculos']]}")
else:
    esperadas = [(1.5 + x * math.cos(math.radians(30)) - y * math.sin(math.radians(30)),
                  x * math.sin(math.radians(30)) + y * math.cos(math.radians(30))) for x, y in
                 [(-0.5, -0.3), (0.5, -0.3), (0.5, 0.3), (-0.5, 0.3)]]
    poligono = d["obstaculos"][0]["poligono"]
    if len(poligono) != 4 or any(min(math.dist(e, q) for q in poligono) > 0.002 for e in esperadas):
        fallos.append(f"huella de la mesa: {poligono}")
json.dumps(d)
with tempfile.TemporaryDirectory() as tmp:
    exportar_decorado.planta(d, Path(tmp) / "planta.png")
    if not (Path(tmp) / "planta.png").exists():
        fallos.append("no hay planta")
if any(o.name.startswith("planta") for o in bpy.data.objects):
    fallos.append("la planta deja objetos temporales en la escena")
if fallos:
    print("FALLOS:\n  " + "\n  ".join(fallos))
    sys.exit(1)
print("decorado correcto")
