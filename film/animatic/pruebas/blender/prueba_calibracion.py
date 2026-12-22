"""Calibrates the signs of poses.CANALES: each channel must move the mannequin the way its name says."""

import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import bpy  # noqa: E402

import maniqui  # noqa: E402
from poses import CANALES  # noqa: E402

coleccion = bpy.data.collections.new("Prueba")
bpy.context.scene.collection.children.link(coleccion)
PERSONA = os.environ.get("PERSONA")      # path to personas/<clave>.blend: the same calibration with a person
if PERSONA:
    import personas  # noqa: E402
    arm, _ = personas.crear("Prueba", {"modelo": PERSONA}, coleccion, rotulo=False)
else:
    arm, _ = maniqui.crear("Prueba", {"color": "#808080", "estatura": 1.98, "figura": "normal", "falda": False},
                           coleccion, rotulo_visible=False)
fallos = []


def pose(valores: dict) -> None:
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0, 0, 0)
    for canal, grados in valores.items():
        hueso, eje, signo = CANALES[canal]
        arm.pose.bones[hueso].rotation_euler[eje] += math.radians(grados) * signo
    bpy.context.view_layer.update()


def cola(h):
    return arm.matrix_world @ arm.pose.bones[h].tail


def raiz_hueso(h):
    return arm.matrix_world @ arm.pose.bones[h].head


def eje_z(h):
    return (arm.matrix_world @ arm.pose.bones[h].matrix).col[2].xyz.normalized()


def comprobar(nombre: str, condicion: bool) -> None:
    if not condicion:
        fallos.append(nombre)


pose({})
altura = cola("spine.006").z
comprobar(f"altura del metarig: 1,98 m (es {altura:.2f})", abs(altura - 1.98) < 0.03)
rodilla, pecho = cola("thigh.L").copy(), cola("spine.003").copy()
for lado in "LR":
    pose({f"flexion-muslo.{lado}": 90})
    comprobar(f"flexion-muslo.{lado} adelanta la rodilla (−Y)", cola(f"thigh.{lado}").y < rodilla.y - 0.3)
    pose({f"flexion-rodilla.{lado}": 90})
    comprobar(f"flexion-rodilla.{lado} lleva el tobillo atrás (+Y)", cola(f"shin.{lado}").y > cola(f"thigh.{lado}").y + 0.25)
    pose({f"bajar-brazo.{lado}": 55})
    comprobar(f"bajar-brazo.{lado} baja la mano al costado", cola(f"hand.{lado}").z < raiz_hueso(f"upper_arm.{lado}").z - 0.45)
    pose({f"adelantar-brazo.{lado}": 60})
    comprobar(f"adelantar-brazo.{lado} lleva la mano delante", cola(f"hand.{lado}").y < raiz_hueso(f"upper_arm.{lado}").y - 0.25)
    pose({f"bajar-brazo.{lado}": 55, f"flexion-codo.{lado}": 90})
    comprobar(f"flexion-codo.{lado} lleva la mano delante", cola(f"hand.{lado}").y < cola(f"upper_arm.{lado}").y - 0.15)
pose({"giro-cabeza": 60})
comprobar("giro-cabeza + mira a la izquierda (+X)", eje_z("spine.006").x > 0.5)
pose({"inclinacion-cabeza": 30})
comprobar("inclinacion-cabeza + mira abajo", eje_z("spine.006").z < -0.3)
pose({"giro-torso": 40})
comprobar("giro-torso + gira a la izquierda (+X)", eje_z("spine.003").x > 0.3)
pose({"inclinacion-torso": 30})
comprobar("inclinacion-torso + echa el pecho delante", cola("spine.003").y < pecho.y - 0.1)

# IK of both hands (created by maniqui.crear): they reach the target and the elbow stays behind and outside the hand
for lado, objetivo_xyz in (("L", (-0.04, -0.17, 1.32)), ("R", (0.04, -0.17, 1.32))):     # arms crossed
    vacio = bpy.data.objects[f"Prueba mano.{lado}"]
    vacio.location = objetivo_xyz
    arm.pose.bones[f"forearm.{lado}"].constraints["IK"].influence = 1.0
pose({})
for lado in "LR":
    muneca, codo = raiz_hueso(f"hand.{lado}"), cola(f"upper_arm.{lado}")
    objetivo = bpy.data.objects[f"Prueba mano.{lado}"].location
    comprobar(f"el IK lleva la muñeca {lado} al objetivo (a {(muneca - objetivo).length:.2f} m)", (muneca - objetivo).length < 0.08)
    comprobar(f"el codo {lado} queda detrás de la mano", codo.y > muneca.y + 0.05)
    comprobar(f"el codo {lado} queda por fuera (x {codo.x:.2f})", abs(codo.x) > 0.17)

if PERSONA:
    ref, _ = maniqui.crear("Ref", {"color": "#808080", "estatura": 1.98, "figura": "normal", "falda": False},
                           coleccion, rotulo_visible=False)
    for lado in "LR":
        ref.pose.bones[f"forearm.{lado}"].constraints["IK"].influence = 0.0
        arm.pose.bones[f"forearm.{lado}"].constraints["IK"].influence = 0.0
    for valores in ({}, {"bajar-brazo.L": 55, "bajar-brazo.R": 55}, {"adelantar-brazo.R": 60, "flexion-codo.R": 90},
                    {"giro-cabeza": 40, "inclinacion-cabeza": 20}, {"flexion-muslo.L": 90, "flexion-rodilla.L": 90}):
        for a in (arm, ref):
            for pb in a.pose.bones:
                pb.rotation_mode, pb.rotation_euler = "XYZ", (0, 0, 0)
            for canal, grados in valores.items():
                hueso, eje, signo = CANALES[canal]
                a.pose.bones[hueso].rotation_euler[eje] += math.radians(grados) * signo
        bpy.context.view_layer.update()
        for h in ("hand.L", "hand.R", "spine.006", "shin.L"):
            d = ((arm.matrix_world @ arm.pose.bones[h].tail) - (ref.matrix_world @ ref.pose.bones[h].tail)).length
            comprobar(f"{valores or 'reposo'}: {h} a {d:.2f} m del maniquí", d < 0.15)

if fallos:
    print("FALLOS:\n  " + "\n  ".join(fallos))
    sys.exit(1)
print("calibración correcta")
