"""personas.crear loads a character model with the same contract as the mannequin, and construir picks character model or mannequin."""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy  # noqa: E402

import construir  # noqa: E402
import persona_prueba  # noqa: E402
import personas  # noqa: E402

fallos = []


def comprobar(nombre, condicion):
    if not condicion:
        fallos.append(nombre)


def vertices(obj):
    bpy.context.view_layer.update()
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return [tuple(round(c, 4) for c in (ev.matrix_world @ v.co)) for v in ev.data.vertices]


coleccion = bpy.data.collections.new("Reparto")
bpy.context.scene.collection.children.link(coleccion)
with tempfile.TemporaryDirectory() as tmp:
    ruta = Path(tmp) / "persona.blend"
    persona_prueba.crear_blend(ruta)
    datos = {"color": "#808080", "estatura": 1.76, "figura": "normal", "falda": False, "modelo": str(ruta)}
    arm, rotulo = personas.crear("Carlos", datos, coleccion, rotulo=True)
    otro, _ = personas.crear("Hermana", datos, coleccion, rotulo=False)       # the same .blend twice

    comprobar("el armature se llama como el personaje", arm.type == "ARMATURE" and arm.name == "Carlos")
    comprobar("el segundo es otro armature", otro.name == "Hermana" and otro != arm)
    comprobar("las mallas llevan el nombre del personaje", {"Carlos cuerpo", "Carlos brazo", "Hermana cuerpo"}
              <= {o.name for o in coleccion.objects})
    comprobar("todo está en la colección del reparto",
              all(o.users_collection[0] == coleccion for o in coleccion.objects))
    comprobar("no queda la colección «Persona» cargada", "Persona" not in bpy.data.collections)
    comprobar("las mallas de Carlos las deforma su armature",
              bpy.data.objects["Carlos brazo"].modifiers["Armature"].object == arm)
    comprobar("IK en los dos antebrazos", all("IK" in arm.pose.bones[f"forearm.{lado}"].constraints for lado in "LR"))
    comprobar("vacíos de las manos", {"Carlos mano.L", "Carlos mano.R"} <= set(bpy.data.objects.keys()))
    comprobar("rótulo de Carlos", rotulo is not None and rotulo.data.body == "Carlos")
    antes, antes_hermana = vertices(bpy.data.objects["Carlos brazo"]), vertices(bpy.data.objects["Hermana brazo"])
    arm.pose.bones["upper_arm.L"].rotation_mode = "XYZ"
    arm.pose.bones["upper_arm.L"].rotation_euler = (0.0, 0.0, 0.8)
    comprobar("girar upper_arm.L mueve el brazo", vertices(bpy.data.objects["Carlos brazo"]) != antes)
    comprobar("y no mueve el brazo de la Hermana", vertices(bpy.data.objects["Hermana brazo"]) == antes_hermana)

    # construir picks: a character model only with --personas and if there is one; otherwise, the usual mannequin
    a, _ = construir.crear_persona("Padre", datos, coleccion, False, con_personas=False)
    comprobar("sin --personas, maniquí", "Padre spine" in bpy.data.objects)
    b, _ = construir.crear_persona("Criado", {**datos, "modelo": None}, coleccion, False, con_personas=True)
    comprobar("sin modelo, maniquí", "Criado spine" in bpy.data.objects)
    c, _ = construir.crear_persona("Madre", datos, coleccion, False, con_personas=True)
    comprobar("con --personas y modelo, persona", "Madre cuerpo" in bpy.data.objects and "Madre spine" not in bpy.data.objects)

    try:
        personas.crear("Nadie", {**datos, "modelo": str(Path(tmp) / "no-existe.blend")}, coleccion, False)
        comprobar("un modelo que falta da error", False)
    except SystemExit as e:
        comprobar("el error dice cómo generarlo", "generar.py" in str(e))

    curvas = construir.animar_labios("Carlos", {"a": [0.0, 1.0, 0.5], "o": [0.0, 0.3, 0.0]}, coleccion)   # «o» does not exist
    fc = construir.curvas(bpy.data.objects["Carlos cuerpo"].data.shape_keys).find('key_blocks["boca a"].value')
    comprobar(f"se anima la boca a de Carlos en sus 2 mallas con forma ({curvas} curvas)", curvas == 2 and fc is not None)
    comprobar("con sus valores", fc is not None and [round(k.co[1], 2) for k in fc.keyframe_points] == [0.0, 1.0, 0.5])
    comprobar("una persona sin formas no se anima", construir.animar_labios("Nadie", {"a": [1.0]}, coleccion) == 0)

if fallos:
    print("FALLOS:\n  " + "\n  ".join(fallos))
    sys.exit(1)
print("personas correctas")
