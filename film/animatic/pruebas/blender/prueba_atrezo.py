"""construir animates the props by state, the form of objects depending on whether they are held, and gesture garments."""

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bmesh  # noqa: E402
import bpy  # noqa: E402

import calendario  # noqa: E402
import construir  # noqa: E402
import decorado as decorado_mod  # noqa: E402
import decorado_prueba  # noqa: E402
import exportar_decorado  # noqa: E402
from escaleta import leer  # noqa: E402
from reparto import Personaje, Reparto  # noqa: E402

fallos = []


def comprobar(nombre, condicion):
    if not condicion:
        fallos.append(nombre)


def cubo(nombre, donde, coleccion, lado=0.1):
    datos = bpy.data.meshes.new(nombre)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=lado)
    bm.to_mesh(datos)
    bm.free()
    o = bpy.data.objects.new(nombre, datos)
    o.location = donde
    coleccion.objects.link(o)
    return o


decorado_prueba.crear()
raiz = bpy.data.collections.new("Atrezo")
bpy.context.scene.collection.children.link(raiz)
estados = {}
for nombre in ("a", "b"):
    estados[nombre] = bpy.data.collections.new(nombre)
    raiz.children.link(estados[nombre])
solo_a = cubo("montón a", (1.5, 1.5, 0.5), estados["a"], lado=0.5)        # in the height range that would block walking
solo_b = cubo("montón b", (1.5, 1.5, 0.5), estados["b"], lado=0.5)
ambos = cubo("en los dos", (1.6, -1.5, 0.5), estados["a"])
estados["b"].objects.link(ambos)
carta = bpy.data.objects["carta"]
mano = cubo("carta (mano)", (0, 0, 0), bpy.data.collections["Objetos"])
mano.parent = carta
prendas_col = bpy.data.collections.new("Prendas")
bpy.context.scene.collection.children.link(prendas_col)
plantilla = cubo("camisa doblándose", (0, 0, -5), prendas_col)
plantilla.hide_render = True
hija = cubo("camisa doblándose cinta", (0, 0, -5), prendas_col, lado=0.02)        # the tape and the needle are children
hija.parent, hija.hide_render = plantilla, True

d = exportar_decorado.datos("prueba")
comprobar(f"el decorado lista los estados ({d.get('atrezo')})", d.get("atrezo") == ["a", "b"])
comprobar("el atrezo no es obstáculo", not any(o["nombre"].startswith(("montón", "en los dos", "camisa"))
                                                  for o in d["obstaculos"]))
with tempfile.TemporaryDirectory() as tmp:
    ruta = Path(tmp) / "prueba.json"
    ruta.write_text(json.dumps(d), encoding="utf-8")
    dec = decorado_mod.cargar(ruta)
reparto = Reparto({"Padre": Personaje("Padre", {"tipo": "element", "id": "p"}, estatura=1.78)})
ESCALETA = """= Prueba  decorado: prueba
@ Padre sentado butaca
[P1 general]
% atrezo a
PADRE. Adelante.
> Padre: gesto doblar-ropa 1.5
% atrezo b
PADRE. Coge la carta.
> Padre: levantarse; coger carta; quieto 1; dejar carta mesa
"""
cal = json.loads(json.dumps(calendario.calcular(leer(ESCALETA, "prueba.txt", "I-2"), reparto, dec,
                                                lambda r: [{"audio": "voces/x.mp3", "recorte": 0.0, "duracion": 1.0}])))
brazos = construir.montar_escena(cal)


def visible(obj, t):
    f = round(t * 24) + 1
    fc = construir.curvas(obj).find("hide_render")
    return fc is not None and fc.evaluate(f) < 0.5


cambio_b = cal["atrezo"][1]["inicio"]
comprobar("estado a al principio", visible(solo_a, 0.1) and not visible(solo_b, 0.1))
comprobar("estado b después", visible(solo_b, cambio_b + 0.1) and not visible(solo_a, cambio_b + 0.1))
comprobar("el objeto de los dos estados se ve siempre", visible(ambos, 0.1) and visible(ambos, cambio_b + 0.1))
coger = next(a for a in cal["acciones"] if a["verbo"] == "coger")
dejar = next(a for a in cal["acciones"] if a["verbo"] == "dejar")
llevando = (coger["fin"] + dejar["inicio"]) / 2
comprobar("antes de cogerla, la carta en reposo", visible(carta, 0.1) and not visible(mano, 0.1))
comprobar("mientras la lleva, la forma «mano»", visible(mano, llevando) and not visible(carta, llevando))
comprobar("sin forma «dejado», al dejarla vuelve la de reposo", visible(carta, dejar["fin"] + 0.2))
gesto = next(a for a in cal["acciones"] if a["verbo"] == "gesto")
prenda = bpy.data.objects.get("Padre camisa doblándose")
comprobar("la prenda del gesto existe por persona", prenda is not None)
if prenda:
    comprobar("se ve solo durante el gesto", visible(prenda, (gesto["inicio"] + gesto["fin"]) / 2)
              and not visible(prenda, gesto["fin"] + 0.5))
    comprobar("va entre las manos", {c.type for c in prenda.constraints} >= {"COPY_LOCATION", "COPY_ROTATION"})
    hijas = [c for c in prenda.children if c.name.startswith("Padre camisa doblándose cinta")]
    comprobar("la copia lleva también sus hijas (cinta, aguja)", len(hijas) == 1)
    comprobar("y se ven cuando la prenda", bool(hijas) and visible(hijas[0], (gesto["inicio"] + gesto["fin"]) / 2)
              and not visible(hijas[0], gesto["fin"] + 0.5))

if fallos:
    print("FALLOS:\n  " + "\n  ".join(fallos))
    sys.exit(1)
print("atrezo correcto")
