from calendario import calcular
from escaleta import leer
from render import huella_plano

BASE = """= I.2 Despacho  decorado: prueba
@ Padre sentado butaca · Carlos fuera puerta
[P1 general]
PADRE. Adelante.
> Carlos: entrar puerta; andar ante-mesa
[P2 padre]
PADRE. Siéntate.
"""


def calendario_con(texto, reparto, decorado, primera=1.0):
    def voz(rep):
        return [{"audio": "voces/x.mp3", "recorte": 0.0, "duracion": primera if rep.linea == 4 else 1.0}]
    return calcular(leer(texto, "x.txt", "I-2"), reparto, decorado, voz)


def test_mover_en_el_tiempo_no_cambia_la_huella(reparto, decorado):
    a = calendario_con(BASE, reparto, decorado, primera=1.0)
    b = calendario_con(BASE, reparto, decorado, primera=1.5)
    assert a["planos"][1]["inicio"] != b["planos"][1]["inicio"]
    assert huella_plano(a, a["planos"][1], "x") == huella_plano(b, b["planos"][1], "x")
    assert huella_plano(a, a["planos"][0], "x") != huella_plano(b, b["planos"][0], "x")


def test_cambiar_el_estado_de_partida_si_cambia_la_huella(reparto, decorado):
    a = calendario_con(BASE, reparto, decorado)
    b = calendario_con(BASE.replace("andar ante-mesa", "andar barometro"), reparto, decorado)
    assert huella_plano(a, a["planos"][1], "x") != huella_plano(b, b["planos"][1], "x")


def test_codigo_o_decorado_distinto_cambia_la_huella(reparto, decorado):
    a = calendario_con(BASE, reparto, decorado)
    assert huella_plano(a, a["planos"][1], "x") != huella_plano(a, a["planos"][1], "y")


def test_blender_desde_el_entorno():
    import subprocess
    import sys
    salida = subprocess.run([sys.executable, "-c", "import render; print(render.BLENDER)"], capture_output=True, text=True,
                            env={**__import__("os").environ, "BLENDER": "/opt/blender/blender"},
                            cwd=str(__import__("pathlib").Path(__file__).resolve().parent.parent))
    assert salida.stdout.strip() == "/opt/blender/blender"
