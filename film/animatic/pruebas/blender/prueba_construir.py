"""Builds a minimal scene with construir.py and checks where mannequins and objects end up, and that it renders."""

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy  # noqa: E402

import calendario  # noqa: E402
import construir  # noqa: E402
import decorado as decorado_mod  # noqa: E402
import decorado_prueba  # noqa: E402
import exportar_decorado  # noqa: E402
from escaleta import leer  # noqa: E402
from reparto import Personaje, Reparto  # noqa: E402

ESCALETA = """= Prueba  decorado: prueba
@ Padre sentado butaca · Carlos fuera puerta
[P1 general]
PADRE. Adelante.
> Carlos: entrar puerta; andar ante-mesa
PADRE. Coge la carta.
> Padre: levantarse; coger carta; quieto 1
"""
fallos = []


def comprobar(nombre, condicion):
    if not condicion:
        fallos.append(nombre)


decorado_prueba.crear()
with tempfile.TemporaryDirectory() as tmp:
    ruta = Path(tmp) / "prueba.json"
    ruta.write_text(json.dumps(exportar_decorado.datos("prueba")), encoding="utf-8")
    dec = decorado_mod.cargar(ruta)
reparto = Reparto({"Padre": Personaje("Padre", {"tipo": "element", "id": "p"}, color="#5a4632", estatura=1.78),
                   "Carlos": Personaje("Carlos", {"tipo": "element", "id": "c"}, color="#d9b75e")})
cal = calendario.calcular(leer(ESCALETA, "prueba.txt", "I-2"), reparto, dec,
                          lambda r: [{"audio": "voces/x.mp3", "recorte": 0.0, "duracion": 1.0}])
cal = json.loads(json.dumps(cal))          # as Blender will read it: from JSON
brazos = construir.montar_escena(cal)
escena = bpy.context.scene
carlos, padre = brazos["Carlos"][0], brazos["Padre"][0]


def fotograma(t):
    return round(t * 24) + 1


andar = next(a for a in cal["acciones"] if a["persona"] == "Carlos" and a["verbo"] == "andar")
coger = next(a for a in cal["acciones"] if a["persona"] == "Padre" and a["verbo"] == "coger")
escena.frame_set(1)
comprobar("Carlos no se ve antes de entrar", carlos.scale.x < 0.01)
comprobar("el Padre empieza sentado (más bajo)", padre.location.z < -0.3)
escena.frame_set(fotograma(andar["fin"]) + 2)
comprobar(f"Carlos llega a ante-mesa (está en {tuple(round(v, 2) for v in carlos.location)})",
          abs(carlos.location.x) < 0.05 and abs(carlos.location.y + 1.0) < 0.05)
escena.frame_set(fotograma(coger["fin"]))
carta = bpy.data.objects["carta"]
muneca = padre.matrix_world @ padre.pose.bones["hand.R"].tail
comprobar(f"la carta va en la mano del Padre (a {(carta.matrix_world.translation - muneca).length:.2f} m)",
          (carta.matrix_world.translation - muneca).length < 0.05)
comprobar("un marcador con cámara por plano",
          [(m.name, m.camera.name) for m in escena.timeline_markers] == [("P1", "general")])
comprobar("los rótulos no proyectan sombra", not any(r.visible_shadow for _a, r in brazos.values()))
comprobar("Workbench a 1280×720", (escena.render.engine, escena.render.resolution_x) == ("BLENDER_WORKBENCH", 1280))
with tempfile.TemporaryDirectory() as tmp:
    escena.frame_set(fotograma(andar["fin"]))
    escena.render.filepath = f"{tmp}/f.png"
    bpy.ops.render.render(write_still=True)
    imagen = bpy.data.images.load(f"{tmp}/f.png")
    pixeles = list(imagen.pixels)
    comprobar("el render no sale negro", sum(pixeles[i] for i in range(0, len(pixeles), 4)) / (len(pixeles) / 4) > 0.05)
if fallos:
    print("FALLOS:\n  " + "\n  ".join(fallos))
    sys.exit(1)
print("construcción correcta")
