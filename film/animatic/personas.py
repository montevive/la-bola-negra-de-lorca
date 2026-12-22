"""The modeled characters (personas/<clave>.blend, from personas/generar.py) instead of the mannequin, with the same
contract as maniqui.crear: returns the armature, named after the character, and its label; creates the
hand empties and the IK.

Runs inside Blender. The character model is 1.98 m tall like the metarig; construir.py applies the scale for height.
"""

import re
from pathlib import Path

import bpy

import maniqui

AQUI = Path(__file__).resolve().parent
COLECCION = "Persona"


def ruta_modelo(modelo: str) -> Path:
    ruta = Path(modelo)
    return ruta if ruta.is_absolute() else AQUI / ruta


def crear(nombre: str, datos: dict, coleccion, rotulo: bool = True) -> tuple:
    ruta = ruta_modelo(datos["modelo"])
    if not ruta.exists():
        raise SystemExit(f"falta el modelo de {nombre}: {ruta} (se genera con personas/generar.py)")
    with bpy.data.libraries.load(str(ruta), link=False) as (origen, destino):
        if COLECCION not in origen.collections:
            raise SystemExit(f"{ruta} no tiene la colección «{COLECCION}»")
        destino.collections = [COLECCION]
    cargada = destino.collections[0]
    armatures = [o for o in cargada.objects if o.type == "ARMATURE"]
    if len(armatures) != 1:
        raise SystemExit(f"{ruta}: la colección «{COLECCION}» tiene que tener un único armature")
    arm = armatures[0]
    for o in list(cargada.objects):
        o.name = nombre if o == arm else f"{nombre} {re.sub(r'[.][0-9]{3}$', '', o.name)}"   # without Blender's «.001»
        cargada.objects.unlink(o)
        coleccion.objects.link(o)
    arm.data.name = nombre
    bpy.data.collections.remove(cargada)
    bpy.context.view_layer.update()
    maniqui.brazos_ik(arm, coleccion)
    return arm, (maniqui.rotulo(nombre, arm, coleccion) if rotulo else None)
