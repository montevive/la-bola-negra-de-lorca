"""Clothing that gets picked up is cloth: the grip follows the hand while carried, does not stretch, falls onto the
table when put down without going through it, and looks folded before being picked up. A gesture garment hangs from
both hands while the gesture lasts."""

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "decorados"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import calendario  # noqa: E402
import construir  # noqa: E402
import decorado as decorado_mod  # noqa: E402
import decorado_prueba  # noqa: E402
import doblado  # noqa: E402
import exportar_decorado  # noqa: E402
import patrones  # noqa: E402
import telas_escena  # noqa: E402
from escaleta import leer  # noqa: E402
from reparto import Personaje, Reparto  # noqa: E402

ESCALETA = """= Prueba  decorado: prueba
@ Padre sentado butaca
[P1 general]
PADRE. Adelante.
> Padre: levantarse; coger bufanda; quieto 1.5; dejar bufanda mesa-cerca; quieto 2.5; gesto doblar-ropa 2.5
> Padre: coger camisa; gesto leer-periodico 2.5; dejar camisa mesa-cerca
> Padre: coger carta; dejar carta mesa-cerca
"""
MESA_Z = 0.78
fallos = []


def comprobar(nombre, condicion):
    if not condicion:
        fallos.append(nombre)


def puntos(o):
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = ev.to_mesh()
    p = [ev.matrix_world @ v.co for v in m.vertices]
    ev.to_mesh_clear()
    return p


decorado_prueba.crear()
mesa = bpy.data.objects.new("mesa de prueba", bpy.data.meshes.new("mesa de prueba"))
v = [(x, y, z) for x in (-0.45, 0.45) for y in (0.10, 0.82) for z in (0.0, MESA_Z)]       # as far as the Father reaches
mesa.data.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
bpy.context.scene.collection.objects.link(mesa)
cerca = bpy.data.objects.new("mesa-cerca", None)            # where the Father's hand reaches the table
cerca.location = (0.0, 0.62, MESA_Z)
bpy.data.collections["Marcas"].objects.link(cerca)
objetos = bpy.data.collections["Objetos"]
bufanda = doblado.bufanda_doblada("bufanda", (0.0, 0.45, MESA_Z + 0.001), coleccion=objetos)
bufanda["tela"] = True
camisa = doblado.camisa_doblada("camisa", (-0.25, 0.45, MESA_Z + 0.001), coleccion=objetos)
camisa["tela"] = "algodon"
bpy.data.objects["carta"]["tela"] = True                   # flagged as cloth, but without a grip group: stays rigid
prendas = bpy.data.collections.new("Prendas")
bpy.context.scene.collection.children.link(prendas)
modelo = patrones.camisa("camisa doblándose", prendas)
modelo["tela"] = True
for q in [modelo, *modelo.children]:
    q.hide_render = q.hide_viewport = True
with tempfile.TemporaryDirectory() as tmp:
    ruta = Path(tmp) / "prueba.json"
    ruta.write_text(json.dumps(exportar_decorado.datos("prueba")), encoding="utf-8")
    dec = decorado_mod.cargar(ruta)
reparto = Reparto({"Padre": Personaje("Padre", {"tipo": "element", "id": "p"}, color="#5a4632", estatura=1.78)})
cal = calendario.calcular(leer(ESCALETA, "prueba.txt", "I-2"), reparto, dec,
                          lambda r: [{"audio": "voces/x.mp3", "recorte": 0.0, "duracion": 1.0}])
cal = json.loads(json.dumps(cal))
brazos = construir.montar_escena(cal)
escena = bpy.context.scene
padre = brazos["Padre"][0]


def fotograma(t):
    return round(t * 24) + 1


coger = next(a for a in cal["acciones"] if a["verbo"] == "coger")
dejar = next(a for a in cal["acciones"] if a["verbo"] == "dejar")
gesto = next(a for a in cal["acciones"] if a["verbo"] == "gesto")
agarre = [v.index for v in bufanda.data.vertices if bufanda.vertex_groups["agarre"].index in [g.group for g in v.groups]]
reposo = [bufanda.matrix_world @ v.co for v in bufanda.data.vertices]
plano = [0.0] * (3 * len(bufanda.data.vertices))           # rest lengths: those of the flat pattern (in the folded one,
bufanda.data.attributes["patron"].data.foreach_get("vector", plano)   # the folds shorten the edges)
plano = [Vector(plano[3 * i:3 * i + 3]) for i in range(len(bufanda.data.vertices))]
aristas = [(e.vertices[0], e.vertices[1], (plano[e.vertices[0]] - plano[e.vertices[1]]).length) for e in bufanda.data.edges]

tela = next(m for m in bufanda.modifiers if m.type == "CLOTH")
antes = fotograma((coger["inicio"] + coger["fin"]) / 2) - telas_escena.RAMPA - 2      # already simulating, not yet picked up
comprobar("ese fotograma está dentro del horneado", tela.point_cache.frame_start < antes)
escena.frame_set(antes)
p = puntos(bufanda)
comprobar("antes de cogerla, la bufanda sigue doblada, quieta (la forma de reposo)",
          max((a - b).length for a, b in zip(p[:len(reposo)], reposo)) < 0.002)
comprobar("la bufanda se ve siempre (es la tela); sus formas rígidas no", not bufanda.hide_render
          and all(o.hide_render for o in bpy.data.objects if o.name.startswith("bufanda (")))
salto, previo, tirones = 0.0, None, 0.0                    # on pick-up, the grip moves to the hand without jumps
for f in range(fotograma((coger["inicio"] + coger["fin"]) / 2) - 3,
               fotograma((coger["inicio"] + coger["fin"]) / 2) + telas_escena.RAMPA + 4):
    escena.frame_set(f)
    p = puntos(bufanda)
    centro = sum((p[i] for i in agarre), p[0] * 0) / len(agarre)
    mano = padre.matrix_world @ padre.pose.bones["hand.R"].tail
    if previo is not None:
        salto = max(salto, (centro - previo[0]).length - (mano - previo[1]).length)
    previo = (centro, mano)
    largos = sorted((p[a] - p[b]).length / max(r, 1e-6) for a, b, r in aristas)
    tirones = max(tirones, largos[-1])
comprobar(f"al cogerla, el agarre no salta (se mueve como mucho {salto:.3f} m más que la mano en un fotograma)", salto < 0.06)
comprobar(f"ni la tela se desgarra al tirar de ella (arista más estirada: ×{tirones:.2f})", tirones < 1.5)
lejos, estirada = 0.0, 0.0
posar = round(telas_escena.POSAR * 24) + 1                 # (at the end it lays it down: the grip leaves the hand)
for f in range(fotograma((coger["inicio"] + coger["fin"]) / 2) + telas_escena.RAMPA + 2,
               fotograma((dejar["inicio"] + dejar["fin"]) / 2) - posar):
    escena.frame_set(f)
    p = puntos(bufanda)
    centro = sum((p[i] for i in agarre), p[0] * 0) / len(agarre)
    mano = padre.matrix_world @ padre.pose.bones["hand.R"].tail
    lejos = max(lejos, (centro - mano).length)
    largos = sorted((p[a] - p[b]).length / max(r, 1e-6) for a, b, r in aristas)
    estirada = max(estirada, largos[int(0.95 * len(largos))])
comprobar(f"mientras la lleva, el agarre va en la mano (a {lejos:.3f} m como mucho)", lejos < 0.02)
comprobar(f"la tela no se estira (aristas al 95 %: ×{estirada:.2f})", estirada < 1.12)
escena.frame_set(fotograma(dejar["fin"]) + 40)
p = puntos(bufanda)
encima = [q for q in p if -0.45 < q.x < 0.45 and 0.10 < q.y < 0.82]
comprobar(f"dejada, se posa en la mesa ({len(encima)} de {len(p)} vértices encima; lo demás cae por el borde)",
          len(encima) > 0.5 * len(p))
dentro = [q.z for q in p if -0.44 < q.x < 0.44 and 0.11 < q.y < 0.81]   # without the part hanging against the table edge
comprobar(f"y no la atraviesa (z mínima {min(dentro, default=-1.0):.3f})", min(dentro, default=-1.0) > MESA_Z - 0.003)
escena.frame_set(fotograma(dejar["fin"]) + 48)
movida = max((a - b).length for a, b in zip(p, puntos(bufanda)))
comprobar(f"y se queda quieta encima (se mueve {movida * 1000:.1f} mm en un tercio de segundo)", movida < 0.005)

copia = next((o for o in bpy.data.objects if o.name.startswith("Padre camisa doblándose")), None)
comprobar("la prenda del gesto es una tela propia del Padre", copia is not None and any(m.type == "CLOTH" for m in copia.modifiers))
if copia is not None:
    lejos = 0.0
    for f in range(fotograma(gesto["inicio"]) + 2, fotograma(gesto["fin"]) - 2, 3):
        escena.frame_set(f)
        p = puntos(copia)
        for lado in ("L", "R"):
            grupo = copia.vertex_groups[f"agarre.{lado}"].index
            idx = [v.index for v in copia.data.vertices if grupo in [g.group for g in v.groups]]
            centro = sum((p[i] for i in idx), p[0] * 0) / len(idx)
            mano = padre.matrix_world @ padre.pose.bones[f"hand.{lado}"].tail
            lejos = max(lejos, (centro - mano).length)
    comprobar(f"durante el gesto, cada agarre va en su mano (a {lejos:.3f} m como mucho)", lejos < 0.03)
    escena.frame_set(fotograma(gesto["inicio"]) + 1)
    manos_z = min((padre.matrix_world @ padre.pose.bones[f"hand.{lado}"].tail).z for lado in ("L", "R"))
    bajo = min(q.z for q in puntos(copia))
    comprobar(f"al empezar el gesto la camisa ya cuelga de las manos (lo más bajo, {manos_z - bajo:.2f} m por debajo)",
              manos_z - bajo > 0.3)
    escena.frame_set(fotograma(gesto["inicio"]) - 2)
    comprobar("fuera del gesto, la prenda no se ve", copia.hide_render)
    escena.frame_set(fotograma((gesto["inicio"] + gesto["fin"]) / 2))
    comprobar("durante el gesto, sí", not copia.hide_render)

leer = next(a for a in cal["acciones"] if a["verbo"] == "gesto" and a["args"]["gesto"] == "leer-periodico")
lejos = {"L": 0.0, "R": 0.0}
# (without the transitions: at the start the left hand is taking it; at the end, it lets go while lowering)
for f in range(fotograma(leer["inicio"]) + telas_escena.RAMPA + 6, fotograma(leer["fin"]) - telas_escena.RAMPA - 6, 3):
    escena.frame_set(f)
    p = puntos(camisa)
    for lado in ("L", "R"):
        grupo = camisa.vertex_groups[f"agarre.{lado}"].index
        idx = [v.index for v in camisa.data.vertices if grupo in [g.group for g in v.groups]]
        centro = sum((p[i] for i in idx), p[0] * 0) / len(idx)
        lejos[lado] = max(lejos[lado], (centro - padre.matrix_world @ padre.pose.bones[f"hand.{lado}"].tail).length)
comprobar(f"al mirarla al trasluz, la camisa va cogida por los dos hombros (a {lejos['L']:.3f} y {lejos['R']:.3f} m de las manos)",
          max(lejos.values()) < 0.03)

comprobar("una prenda sin agarre no rompe la construcción: se queda rígida",
          not any(m.type == "CLOTH" for m in bpy.data.objects["carta"].modifiers))

if fallos:
    print("FALLOS:\n  " + "\n  ".join(fallos))
    sys.exit(1)
print("telas en escena correctas")
