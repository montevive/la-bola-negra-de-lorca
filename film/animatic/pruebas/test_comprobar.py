import pytest

from comprobar import comprobar
from escaleta import leer

BUENA = """= I.2 Despacho  decorado: prueba
@ Padre sentado butaca · Carlos fuera puerta · carta en mesa
[P1 general]
PADRE. Adelante.
> Carlos: entrar puerta; andar ante-mesa
[P2 padre]
PADRE. *(Sin levantar los ojos del periódico.)* Siéntate.   > Padre: tocar carta 2
& Carlos: mirar barómetro
"""
REPLICAS = {("PADRE", "Adelante."), ("PADRE", "Siéntate.")}


def errores(texto, reparto, decorado):
    return comprobar(leer(texto, "x.txt"), reparto, decorado, REPLICAS, {"cabeza-baja"}, set())


def test_escaleta_buena(reparto, decorado):
    assert errores(BUENA, reparto, decorado) == []


@pytest.mark.parametrize("cambio, trozo", [
    (("decorado: prueba", "decorado: otro"), "el decorado es «prueba»"),
    (("[P2 padre]", "[P2 grua]"), "cámara «grua»"),
    (("andar ante-mesa", "andar balcón"), "marca «balcón»"),
    (("entrar puerta", "entrar butaca"), "no es una puerta"),
    (("tocar carta 2", "tocar tintero 2"), "no sé qué es «tintero»"),
    (("PADRE. Adelante.", "PADRE. Pase."), "no está en la obra"),
    (("PADRE. Adelante.", "MADRE. Adelante."), "«MADRE» no está en el reparto"),
    (("& Carlos: mirar barómetro", "& Criado: mirar barómetro"), "no está en el estado inicial"),
    (("carta en mesa", "carta en suelo"), "marca «suelo»"),
    (("Padre sentado butaca", "Padre sentado ante-mesa"), "no es un asiento"),
    (("& Carlos: mirar barómetro", "& Carlos: gesto bailar"), "gesto desconocido"),
    (("& Carlos: mirar barómetro", "♪ trueno"), "no hay efecto «trueno»"),
    (("& Carlos: mirar barómetro", "& Carlos: mover carta mesa con Criado"), "«Criado» no está en el estado inicial"),
    (("& Carlos: mirar barómetro", "& Carlos: dar carta mesa"), "«mesa» no es un personaje en escena"),
    (("& Carlos: mirar barómetro", "& Carlos: postura volar"), "gesto desconocido"),
])
def test_errores(reparto, decorado, cambio, trozo):
    lista = errores(BUENA.replace(*cambio), reparto, decorado)
    assert any(trozo in e for e in lista), lista


def test_libre_salta_la_comprobacion_de_la_obra(reparto, decorado):
    assert errores(BUENA.replace("PADRE. Adelante.", "PADRE. {libre} Pase."), reparto, decorado) == []


def test_error_lleva_archivo_y_linea(reparto, decorado):
    assert errores(BUENA.replace("PADRE. Adelante.", "PADRE. Pase."), reparto, decorado)[0].startswith("x.txt:4: ")


def test_estado_de_atrezo_que_no_existe(reparto, decorado):
    from comprobar import comprobar
    from escaleta import leer
    decorado.atrezo = ["maleta-poca"]
    esc = leer("= T  decorado: prueba\n@ Padre sentado butaca\n[P1 general]\n% atrezo maleta-poca\n% atrezo otro\n~ 1\n")
    errores = comprobar(esc, reparto, decorado, set(), set(), set())
    assert len(errores) == 1 and "otro" in errores[0] and "5" in errores[0]
