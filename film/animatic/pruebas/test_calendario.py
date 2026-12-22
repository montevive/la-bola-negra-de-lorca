import math

import pytest

from calendario import FPS, calcular, estado_en
from escaleta import ErrorEscaleta, leer

BASE = """= I.2 Despacho  decorado: prueba
@ Padre sentado butaca · Carlos fuera puerta
[P1 general]
PADRE. Adelante.
> Carlos: entrar puerta; andar ante-mesa
[P2 padre]
PADRE. Siéntate.
"""


def voz(_replica):
    return [{"audio": "voces/x.mp3", "recorte": 0.0, "duracion": 1.0}]


def cal(texto, reparto, decorado, voz_de=voz):
    return calcular(leer(texto, "x.txt", "I-2"), reparto, decorado, voz_de)


def acciones(c, persona, verbo=None):
    return [a for a in c["acciones"] if a["persona"] == persona and (verbo is None or a["verbo"] == verbo) and not a["auto"]]


def test_replicas_en_fila_con_pausa_y_silencio(reparto, decorado):
    c = cal("= T  decorado: prueba\n@ Padre sentado butaca\n[P1 general]\nPADRE. Uno.\nPADRE. Dos.\n~ 2\nPADRE. Tres.\n",
            reparto, decorado)
    # each step is rounded to the frame: errors add up to a couple of frames
    assert [(x["inicio"], x["fin"]) for x in c["replicas"]] == [
        pytest.approx((0.0, 1.0)), pytest.approx((1.4, 2.4), abs=1 / FPS), pytest.approx((4.8, 5.8), abs=2 / FPS)]
    assert c["duracion"] == pytest.approx(5.8 + 0.4 + 1.0, abs=2 / FPS)


def test_bloqueante_espera_a_la_cadena(reparto, decorado):
    c = cal(BASE, reparto, decorado)
    entrar, andar = acciones(c, "Carlos")
    assert entrar["inicio"] == pytest.approx(1.4, abs=1 / FPS)
    assert entrar["fin"] - entrar["inicio"] == pytest.approx(1.0 / 1.1, abs=1 / FPS)
    assert andar["args"]["ruta"] == [pytest.approx([-2.0, -1.0]), pytest.approx([0.0, -1.0])]
    assert andar["fin"] - andar["inicio"] == pytest.approx(2.0 / 1.1, abs=1 / FPS)
    assert c["replicas"][1]["inicio"] == andar["fin"]


def test_accion_de_una_replica_no_la_alarga(reparto, decorado):
    c = cal(BASE.replace("PADRE. Adelante.", "PADRE. Adelante.  > Padre: tocar carta 3"), reparto, decorado)
    tocar = acciones(c, "Padre", "tocar")[0]
    assert (tocar["inicio"], tocar["fin"]) == (0.0, 3.0)
    assert acciones(c, "Carlos", "entrar")[0]["inicio"] == pytest.approx(1.4, abs=1 / FPS)


def test_desfase_y_simultanea(reparto, decorado):
    texto = BASE.replace("PADRE. Siéntate.", "PADRE. Siéntate.  > +0.5 Padre: mirar barometro\n& Carlos: mirar Padre")
    c = cal(texto, reparto, decorado)
    inicio = c["replicas"][1]["inicio"]
    assert acciones(c, "Padre", "mirar")[0]["inicio"] == pytest.approx(inicio + 0.5, abs=1 / FPS)
    assert acciones(c, "Carlos", "mirar")[0]["inicio"] == inicio


def test_cola_por_persona_y_aviso(reparto, decorado):
    texto = ("= T  decorado: prueba\n@ Padre sentado butaca\n[P1 general]\n"
             "PADRE. Uno.  > Padre: tocar carta 3\nPADRE. Dos.  > Padre: mirar barometro\n")
    c = cal(texto, reparto, decorado)
    assert acciones(c, "Padre", "mirar")[0]["inicio"] == 3.0
    assert any("Padre sigue ocupado" in a for a in c["avisos"])


def test_acciones_de_cada_persona_no_se_solapan(reparto, decorado):
    texto = BASE + "> Padre: levantarse; andar barometro; tocar barómetro 1\n& Padre: mirar Carlos\n> Carlos: mirar Padre 3\n"
    c = cal(texto, reparto, decorado)
    for persona in ("Padre", "Carlos"):
        tramos = [(a["inicio"], a["fin"]) for a in acciones(c, persona)]
        assert all(i >= 0 and f > i for i, f in tramos)
        assert all(b[0] >= a[1] - 1e-9 for a, b in zip(tramos, tramos[1:]))


def test_redondeo_a_fotogramas(reparto, decorado):
    c = cal(BASE, reparto, decorado)
    tiempos = [x[k] for lista in ("acciones", "replicas", "planos") for x in c[lista] for k in ("inicio", "fin")]
    assert all(abs(t * FPS - round(t * FPS)) < 1e-6 for t in tiempos)


def test_planos(reparto, decorado):
    c = cal(BASE, reparto, decorado)
    p1, p2 = c["planos"]
    assert (p1["n"], p1["camara"], p1["inicio"]) == (1, "general", 0.0)
    assert p1["fin"] == p2["inicio"] == c["replicas"][1]["inicio"] and p2["fin"] == c["duracion"]


def test_dos_cortes_seguidos(reparto, decorado):
    with pytest.raises(ErrorEscaleta, match="dos cortes seguidos"):
        cal(BASE.replace("[P2 padre]", "[P2 padre]\n[P3 general]"), reparto, decorado)


@pytest.mark.parametrize("linea, trozo", [
    ("> Padre: andar ante-mesa", "levantarse"),
    ("> Carlos: dejar carta mesa", "no tiene «carta»"),
    ("> Padre: levantarse; andar ante-mesa; sentarse", "no está en un asiento"),
])
def test_errores_de_estado(reparto, decorado, linea, trozo):
    texto = "= T  decorado: prueba\n@ Padre sentado butaca · Carlos de-pie ante-mesa\n[P1 general]\n" + linea + "\n"
    with pytest.raises(ErrorEscaleta, match=trozo):
        cal(texto, reparto, decorado)


def test_fuera_de_escena_tiene_que_entrar(reparto, decorado):
    with pytest.raises(ErrorEscaleta, match="entrar"):
        cal("= T  decorado: prueba\n@ Carlos fuera puerta\n[P1 general]\n> Carlos: andar ante-mesa\n", reparto, decorado)


def test_miradas_y_habla_automaticas(reparto, decorado):
    c = cal(BASE, reparto, decorado)
    auto = [a for a in c["acciones"] if a["auto"]]
    hablar = [a for a in auto if a["verbo"] == "hablar"]
    assert [(a["persona"], a["inicio"]) for a in hablar] == [("Padre", 0.0), ("Padre", c["replicas"][1]["inicio"])]
    miradas = [a for a in auto if a["verbo"] == "mirar"]
    assert len(miradas) == 1 and miradas[0]["persona"] == "Carlos"      # at the first line Carlos is still outside
    assert miradas[0]["args"]["objetivo"] == {"tipo": "persona", "nombre": "Padre"}


def test_quien_esta_ocupado_no_mira_al_que_habla(reparto, decorado):
    c = cal(BASE.replace("PADRE. Siéntate.", "PADRE. Siéntate.  > Carlos: mirar barometro 2"), reparto, decorado)
    assert not [a for a in c["acciones"] if a["auto"] and a["verbo"] == "mirar"]


def test_estado_en(reparto, decorado):
    c = cal(BASE + "> Carlos: coger carta\n", reparto, decorado)
    antes, despues = estado_en(c, 0.5), estado_en(c, c["duracion"])
    assert antes["personajes"]["Carlos"]["presente"] is False
    assert despues["personajes"]["Carlos"]["presente"] is True
    assert despues["personajes"]["Carlos"]["pos"] == [0.0, -1.0]
    assert math.cos(despues["personajes"]["Carlos"]["angulo"]) == pytest.approx(-1.0)
    assert despues["objetos"]["carta"]["con"] == "Carlos"
    assert any("coge «carta» a 1.5 m" in a for a in c["avisos"])


def test_mover_un_objeto_con_pasajero(reparto, decorado):
    texto = ("= T  decorado: prueba\n@ Padre sentado butaca · Carlos de-pie ante-mesa\n[P1 general]\n"
             "> Padre: mover carta barometro con Carlos 2\n")
    c = cal(texto, reparto, decorado)
    mover = acciones(c, "Padre", "mover")[0]
    assert mover["args"]["desde"] == [0.0, 0.5, 0.79] and mover["args"]["hasta"] == [2.0, 0.0, 0.79]
    viajar = acciones(c, "Carlos", "viajar")[0]
    assert (viajar["inicio"], viajar["fin"]) == (mover["inicio"], mover["fin"])
    assert viajar["args"]["delta"] == pytest.approx([2.0, -0.5])
    final = estado_en(c, c["duracion"])
    assert final["objetos"]["carta"]["pos"] == [2.0, 0.0, 0.79]
    assert final["personajes"]["Carlos"]["pos"] == pytest.approx([2.0, -1.5])


def test_dar_pasa_el_objeto_a_otra_persona(reparto, decorado):
    texto = ("= T  decorado: prueba\n@ Padre de-pie ante-mesa · Carlos de-pie barometro · carta con Padre\n[P1 general]\n"
             "> Padre: dar carta Carlos\n")
    c = cal(texto, reparto, decorado)
    dar = acciones(c, "Padre", "dar")[0]
    assert dar["args"] == {"objeto": "carta", "a": "Carlos"}
    assert estado_en(c, c["duracion"])["objetos"]["carta"]["con"] == "Carlos"


def test_no_se_puede_dar_lo_que_no_se_tiene(reparto, decorado):
    with pytest.raises(ErrorEscaleta, match="no tiene «carta»"):
        cal("= T  decorado: prueba\n@ Padre de-pie ante-mesa · Carlos de-pie barometro\n[P1 general]\n> Padre: dar carta Carlos\n",
            reparto, decorado)


CAJA = [[-1.2, -1.5], [-0.8, -1.5], [-0.8, -0.5], [-1.2, -0.5]]     # a piece of furniture between the door and the table


def test_andar_rodea_los_muebles(reparto, decorado):
    from navegacion import RADIO, cruza, ensanchar
    recto = acciones(cal(BASE, reparto, decorado), "Carlos", "andar")[0]
    decorado.obstaculos = [CAJA]
    andar = acciones(cal(BASE, reparto, decorado), "Carlos", "andar")[0]
    ruta = andar["args"]["ruta"]
    assert ruta[0] == pytest.approx([-2.0, -1.0]) and ruta[-1] == pytest.approx([0.0, -1.0]) and len(ruta) > 2
    assert not any(cruza(u, w, ensanchar(CAJA, RADIO - 0.01)) for u, w in zip(ruta, ruta[1:]))
    assert andar["fin"] - andar["inicio"] > recto["fin"] - recto["inicio"]


def test_sin_paso_avisa_y_va_recto(reparto, decorado):
    decorado.obstaculos = [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]] for x0, y0, x1, y1 in     # a small closed room
                           [(-2.8, -1.8, -1.2, -1.7), (-2.8, -0.3, -1.2, -0.2), (-2.8, -1.7, -2.7, -0.3), (-1.3, -1.7, -1.2, -0.3)]]
    c = cal(BASE, reparto, decorado)
    assert acciones(c, "Carlos", "andar")[0]["args"]["ruta"] == [pytest.approx([-2.0, -1.0]), pytest.approx([0.0, -1.0])]
    assert any("Carlos" in a and "ante-mesa" in a and "paso" in a for a in c["avisos"])


def test_marca_de_pie_dentro_de_un_mueble_avisa(reparto, decorado):
    decorado.obstaculos = [[[-0.3, -1.3], [0.3, -1.3], [0.3, -0.7], [-0.3, -0.7]]]     # a table on top of ante-mesa
    c = cal(BASE, reparto, decorado)
    assert any("ante-mesa" in a and "dentro" in a for a in c["avisos"])


def test_modelo_pasa_al_calendario(decorado):
    from reparto import Personaje, Reparto
    rep = Reparto({"Padre": Personaje("Padre", {"tipo": "element", "id": "p"}, modelo="personas/padre.blend"),
                   "Carlos": Personaje("Carlos", {"tipo": "element", "id": "c"})})
    c = cal("= T  decorado: prueba\n@ Padre sentado butaca · Carlos de-pie ante-mesa\n[P1 general]\nPADRE. Uno.\n",
            rep, decorado)
    assert c["personajes"]["Padre"]["modelo"] == "personas/padre.blend"
    assert "modelo" not in c["personajes"]["Carlos"]


def test_atrezo_en_el_calendario_sin_mover_nada(reparto, decorado):
    base = ("= T  decorado: prueba\n@ Padre sentado butaca · Carlos fuera puerta\n[P1 general]\n{a}"
            "& Carlos: entrar puerta\nPADRE. Uno.\n{b}[P2 padre]\nPADRE. Dos.\n")
    sin = cal(base.format(a="", b=""), reparto, decorado)
    con = cal(base.format(a="% atrezo uno\n", b="% atrezo dos +0.5\n"), reparto, decorado)
    clave = lambda c: ([(p["n"], p["inicio"], p["fin"]) for p in c["planos"]],          # noqa: E731
                       [(a["persona"], a["verbo"], a["inicio"], a["fin"]) for a in c["acciones"]], c["duracion"])
    assert clave(con) == clave(sin)
    assert [(x["estado"], x["inicio"]) for x in con["atrezo"]] == [("uno", 0.0), ("dos", pytest.approx(
        con["replicas"][0]["fin"] + 0.4 + 0.5, abs=1 / FPS))]
    assert sin["atrezo"] == []


def test_atrezo_al_empezar_una_accion(reparto, decorado):
    c = cal("= T  decorado: prueba\n@ Padre de-pie ante-mesa\n[P1 general]\n% atrezo tapada al Padre tocar\n"
            "> Padre: quieto 1; tocar carta 1\n", reparto, decorado)
    tocar = next(a for a in c["acciones"] if a["verbo"] == "tocar")
    assert c["atrezo"] == [{"estado": "tapada", "inicio": tocar["inicio"], "linea": 4}]


def test_atrezo_atado_a_una_accion_que_no_llega(reparto, decorado):
    from escaleta import ErrorEscaleta
    with pytest.raises(ErrorEscaleta, match="tocar"):
        cal("= T  decorado: prueba\n@ Padre de-pie ante-mesa\n[P1 general]\n% atrezo tapada al Padre tocar\n~ 1\n",
            reparto, decorado)
