from pathlib import Path

import pytest

from escaleta import Bloque, Corte, Efecto, ErrorEscaleta, Replica, Silencio, cuadro_de, leer

EJEMPLO = """\
= I.1 Gabinete    decorado: gabinete    pausa: 0.5
@ Carlos sentado diván · Hermana fuera puerta-izq · carta en mesa · periódico con Padre

[P1 general]
# Dan las tres de la tarde en un reloj.
♪ campanadas-3 +0.5 vol -6
~ 1,5
> Carlos: levantarse; andar balcón por mesa; mirar calle 2; dudar
[P2 puerta]
HERMANA. *(Entrando.)* ¿No ibas a salir?    > +0.3 Hermana: entrar puerta-izq; andar centro
& Carlos: mirar Hermana
CARLOS. {bajo, lento, toma 2} No.
"""


def test_cabecera_y_estado_inicial():
    e = leer(EJEMPLO, "I-1-gabinete.txt", "I-1")
    assert (e.cuadro, e.titulo, e.decorado, e.luz, e.pausa) == ("I-1", "I.1 Gabinete", "gabinete", None, 0.5)
    assert [(i.sujeto, i.estado, i.lugar) for i in e.inicial] == [
        ("Carlos", "sentado", "diván"), ("Hermana", "fuera", "puerta-izq"),
        ("carta", "en", "mesa"), ("periódico", "con", "Padre")]


def test_pasos():
    p = leer(EJEMPLO).pasos
    assert [type(x) for x in p] == [Corte, Efecto, Silencio, Bloque, Corte, Replica, Bloque, Replica]
    assert (p[0].n, p[0].camara) == (1, "general")
    assert (p[1].nombre, p[1].desfase, p[1].vol) == ("campanadas-3", 0.5, -6.0)
    assert p[2].segundos == 1.5
    acciones = p[3].cadena.acciones
    assert [a.verbo for a in acciones] == ["levantarse", "andar", "mirar", "dudar"]
    assert acciones[1].args == {"marca": "balcón", "por": "mesa"}
    assert (acciones[2].args, acciones[2].duracion) == ({"objetivo": "calle"}, 2.0)
    assert not p[3].simultanea and p[6].simultanea


def test_replica_con_acciones_y_matices():
    p = leer(EJEMPLO).pasos
    hermana, carlos = p[5], p[7]
    assert (hermana.nombre, hermana.texto) == ("HERMANA", "*(Entrando.)* ¿No ibas a salir?")
    assert (hermana.cadena.persona, hermana.cadena.desfase) == ("Hermana", 0.3)
    assert [a.verbo for a in hermana.cadena.acciones] == ["entrar", "andar"]
    assert carlos.matices == {"bajo": True, "lento": True, "toma": 2} and carlos.texto == "No."


def test_nombres_con_espacios_y_tildes():
    e = leer("= II Casino  decorado: casino\n@ José Manuel de-pie ventanal\n[P1 general]\n"
             "JOSÉ MANUEL. Ya está.  > José Manuel: mirar Don Pancracio; señalar urna\n")
    r = e.pasos[1]
    assert r.nombre == "JOSÉ MANUEL" and r.cadena.persona == "José Manuel"
    assert r.cadena.acciones[0].args == {"objetivo": "Don Pancracio"}
    assert r.cadena.acciones[1].verbo == "señalar"


def test_tabuladores_crlf_y_espacios_finales():
    e = leer("= T  decorado: d\r\n@ Carlos de-pie a\r\n\r\n[P1 general]\t\r\nCARLOS.\tNo.   \r\n")
    assert e.pasos[1].texto == "No."


@pytest.mark.parametrize("texto, linea, trozo", [
    ("@ Carlos de-pie a\n", 1, "cabecera"),
    ("= T  decorado: d\n[P1 general]\n", 2, "estado inicial"),
    ("= T  decorado: d\n@ Carlos de-pie a\nCARLOS. No.\n", 3, "primer paso"),
    ("= T  decorado: d\n@ Carlos de-pie a\n[P1 general]\n> Carlos: volar techo\n", 4, "volar"),
    ("= T  decorado: d\n@ Carlos de-pie a\n[P1 general]\n> Carlos: andar\n", 4, "andar"),
    ("= T  decorado: d\n@ Carlos de-pie a\n[P1 general]\n> Carlos: quieto\n", 4, "segundos"),
    ("= T  decorado: d\n@ Carlos de-pie a\n[P1 general]\nCARLOS. {susurro} No.\n", 4, "susurro"),
    ("= T  decorado: d\n@ Carlos de-pie a\n[P1 general]\ncarlos dice no\n", 4, "no entiendo"),
    ("= T  decorado: d\n@ Carlos flotando a\n", 2, "no entiendo"),
    ("= T\n", 1, "decorado"),
    ("= T  decorado: d\n@ Carlos de-pie a\n", 2, "pasos"),
])
def test_errores_con_linea(texto, linea, trozo):
    with pytest.raises(ErrorEscaleta) as e:
        leer(texto, "x.txt")
    assert e.value.linea == linea and trozo in e.value.mensaje
    assert str(e.value).startswith(f"x.txt:{linea}: ")


def test_cuadro_de():
    nombres = ("I-2-despacho.txt", "II-casino.txt", "III-1-galeria.txt")
    assert [cuadro_de(Path(n)) for n in nombres] == ["I-2", "II", "III-1"]


def test_mover_con_pasajero():
    a = leer("= T  decorado: d\n@ José Manuel de-pie a\n[P1 general]\n> José Manuel: mover coche fin-calle con Carlos 4\n").pasos[1].cadena.acciones[0]
    assert (a.verbo, a.args, a.duracion) == ("mover", {"objeto": "coche", "marca": "fin-calle", "con": "Carlos"}, 4.0)


def test_dar_a_una_persona_con_nombre_compuesto():
    a = leer("= T  decorado: d\n@ Carlos de-pie a\n[P1 general]\n> Carlos: dar carta José Manuel 2\n").pasos[1].cadena.acciones[0]
    assert (a.verbo, a.args, a.duracion) == ("dar", {"objeto": "carta", "objetivo": "José Manuel"}, 2.0)


def test_atrezo():
    from escaleta import Atrezo
    esc = leer("= T  decorado: d\n@ Padre sentado butaca\n[P1 general]\n% atrezo maleta-poca\n% atrezo maleta-tapada +3.71\n")
    a, b = esc.pasos[1], esc.pasos[2]
    assert isinstance(a, Atrezo) and (a.estado, a.desfase) == ("maleta-poca", 0.0)
    assert (b.estado, b.desfase) == ("maleta-tapada", 3.71)


def test_atrezo_mal_escrito():
    with pytest.raises(ErrorEscaleta, match="atrezo"):
        leer("= T  decorado: d\n@ Padre sentado butaca\n[P1 general]\n% maleta\n")


def test_atrezo_atado_a_una_accion():
    esc = leer("= T  decorado: d\n@ Padre sentado butaca\n[P1 general]\n% atrezo tapada al José Manuel tocar\n")
    assert (esc.pasos[1].estado, esc.pasos[1].ancla) == ("tapada", ("José Manuel", "tocar"))
