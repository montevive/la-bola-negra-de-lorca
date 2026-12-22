import math

import pytest

from calendario import calcular
from escaleta import leer
from movimiento import canales, fotogramas, manos, objetos, pistas, raiz, rumbo_en_ruta

BASE = """= I.2 Despacho  decorado: prueba
@ Padre sentado butaca · Carlos fuera puerta
[P1 general]
PADRE. Adelante.  > Padre: tocar carta 3
> Carlos: entrar puerta; andar ante-mesa
[P2 padre]
PADRE. Siéntate.
"""


def voz(_):
    return [{"audio": "voces/x.mp3", "recorte": 0.0, "duracion": 1.0}]


@pytest.fixture
def cal(reparto, decorado):
    return calcular(leer(BASE, "x.txt", "I-2"), reparto, decorado, voz)


def accion(cal, persona, verbo):
    return next(a for a in cal["acciones"] if a["persona"] == persona and a["verbo"] == verbo and not a["auto"])


def test_entrar_y_andar(cal):
    entrar, andar = accion(cal, "Carlos", "entrar"), accion(cal, "Carlos", "andar")
    assert raiz(cal, "Carlos", 0.0)["visible"] is False
    assert raiz(cal, "Carlos", entrar["inicio"] + 0.01)["visible"] is True
    medio = raiz(cal, "Carlos", (andar["inicio"] + andar["fin"]) / 2)
    assert -2.0 < medio["pos"][0] < 0.0 and medio["pos"][1] == pytest.approx(-1.0) and medio["andando"] is not None
    final = raiz(cal, "Carlos", andar["fin"] + 0.1)
    assert final["pos"][:2] == pytest.approx([0.0, -1.0]) and final["andando"] is None
    assert math.cos(final["angulo"]) == pytest.approx(-1.0, abs=1e-6)


def test_sentado_baja_y_retrocede(cal):
    rz = raiz(cal, "Padre", 0.0)
    assert rz["sentado"] == 1.0
    assert rz["pos"] == pytest.approx([0.0, 1.25, -(0.54 * 1.78 - 0.48)])
    assert canales(cal, "Padre", 0.0, rz)["flexion-muslo.L"] == pytest.approx(90.0)


def test_mirada_al_que_habla(cal):
    t = cal["replicas"][1]["inicio"] + 0.6          # Carlos's automatic look has already turned
    c = canales(cal, "Carlos", t)
    assert c["giro-cabeza"] == pytest.approx(0.0, abs=1.0)
    assert 5.0 < c["inclinacion-cabeza"] < 15.0     # the Father is seated: Carlos looks slightly down


def test_mirada_lateral_reparte_cabeza_y_torso(reparto, decorado):
    c = calcular(leer(BASE + "> Carlos: mirar barómetro 2\n", "x.txt"), reparto, decorado, voz)
    mirar = accion(c, "Carlos", "mirar")
    valores = canales(c, "Carlos", mirar["inicio"] + 0.8)
    assert valores["giro-cabeza"] == pytest.approx(-50.0, abs=0.5)          # to the right: negative
    assert valores["giro-torso"] == pytest.approx(-17.4, abs=1.0)


def test_mano_alcanza_y_suelta(cal):
    assert manos(cal, "Padre", 0.0)["R"][1] == pytest.approx(0.0)
    destino, peso = manos(cal, "Padre", 1.5)["R"]
    assert peso == pytest.approx(1.0) and destino == pytest.approx([0.0, 0.5, 0.79])
    assert manos(cal, "Padre", 1.5)["L"][1] == 0.0
    assert manos(cal, "Padre", 3.2)["R"][1] == 0.0


def test_gesto_de_brazos_lleva_las_dos_manos_por_ik(reparto, decorado):
    texto = BASE.replace("  > Padre: tocar carta 3", "") + "> Carlos: gesto brazos-cruzados 2\n"
    c = calcular(leer(texto, "x.txt"), reparto, decorado, voz)
    g = accion(c, "Carlos", "gesto")
    m = manos(c, "Carlos", g["inicio"] + 1.0)
    escala = 1.72 / 1.76
    # Carlos is at ante-mesa (0, −1) facing +Y: his left is −X and his front +Y
    assert m["L"][1] == pytest.approx(1.0) and m["R"][1] == pytest.approx(1.0)
    assert m["L"][0] == pytest.approx([0.04 * escala, -1.0 + 0.15 * escala, 1.17 * escala], abs=1e-6)
    assert m["R"][0] == pytest.approx([-0.04 * escala, -1.0 + 0.15 * escala, 1.17 * escala], abs=1e-6)
    assert manos(c, "Carlos", g["inicio"])["L"][1] == pytest.approx(0.0)


def test_gesto_entra_y_sale(reparto, decorado):
    sin_tocar = BASE.replace("  > Padre: tocar carta 3", "")          # touching would make the Father look at the letter
    c = calcular(leer(sin_tocar + "> Padre: gesto cabeza-baja 2\n", "x.txt"), reparto, decorado, voz)
    g = accion(c, "Padre", "gesto")
    assert canales(c, "Padre", g["inicio"])["inclinacion-cabeza"] == pytest.approx(0.0, abs=3.0)
    assert canales(c, "Padre", g["inicio"] + 1.0)["inclinacion-cabeza"] == pytest.approx(35.0, abs=3.0)


def test_objetos_cambian_de_mano_a_mitad_de_la_accion(reparto, decorado):
    c = calcular(leer(BASE + "> Padre: levantarse; coger carta; dejar carta ante-mesa\n", "x.txt"), reparto, decorado, voz)
    coger, dejar = accion(c, "Padre", "coger"), accion(c, "Padre", "dejar")
    assert objetos(c, coger["inicio"])["carta"]["con"] is None
    assert objetos(c, (coger["inicio"] + coger["fin"]) / 2 + 0.01)["carta"]["con"] == "Padre"
    assert objetos(c, dejar["fin"])["carta"] == {"pos": [0.0, -1.0, 0.0], "con": None}


def test_pistas_tienen_un_valor_por_fotograma(cal):
    p = pistas(cal, "Padre")
    n = fotogramas(cal)
    assert len(p["raiz"]) == len(p["manos"]["L"]) == len(p["manos"]["R"]) == n
    assert all(len(v) == n for v in p["canales"].values())


def test_rotulos_ocultos_de_quien_esta_pegado_a_la_camara(cal):
    from movimiento import rotulos_visibles
    # P1 from afar; P2 over Carlos's shoulder (at ante-mesa, 1.4 m from this camera)
    camaras = {"general": (-4.0, 4.0, 2.0), "padre": (-0.25, -2.0, 1.6)}
    visibles = rotulos_visibles(cal, camaras)
    assert visibles[0] == {"Padre": True, "Carlos": True}
    assert visibles[1] == {"Padre": True, "Carlos": False}


def test_mover_desplaza_el_objeto_y_al_pasajero(reparto, decorado):
    texto = ("= T  decorado: prueba\n@ Padre sentado butaca · Carlos de-pie ante-mesa\n[P1 general]\n"
             "> Padre: mover carta barometro con Carlos 2\n")
    c = calcular(leer(texto, "x.txt"), reparto, decorado, voz)
    m = accion(c, "Padre", "mover")
    medio = (m["inicio"] + m["fin"]) / 2
    assert objetos(c, medio)["carta"]["pos"] == pytest.approx([1.0, 0.25, 0.79])
    assert objetos(c, m["fin"])["carta"]["pos"] == pytest.approx([2.0, 0.0, 0.79])
    assert raiz(c, "Carlos", medio)["pos"][:2] == pytest.approx([1.0, -1.25])
    assert raiz(c, "Carlos", m["fin"] + 0.1)["pos"][:2] == pytest.approx([2.0, -1.5])


def test_quien_entra_por_una_puerta_alta_queda_a_su_altura(reparto, decorado):
    texto = "= T  decorado: prueba\n@ Carlos fuera ventanita\n[P1 general]\n> Carlos: entrar ventanita\n"
    c = calcular(leer(texto, "x.txt"), reparto, decorado, voz)
    entrar = accion(c, "Carlos", "entrar")
    assert raiz(c, "Carlos", entrar["fin"] + 0.1)["pos"][2] == pytest.approx(3.4)


def test_dar_cambia_de_mano_a_mitad_y_la_mano_va_hacia_quien_recibe(reparto, decorado):
    texto = ("= T  decorado: prueba\n@ Padre de-pie ante-mesa · Carlos de-pie barometro · carta con Padre\n[P1 general]\n"
             "> Padre: dar carta Carlos 2\n")
    c = calcular(leer(texto, "x.txt"), reparto, decorado, voz)
    d = accion(c, "Padre", "dar")
    assert objetos(c, d["inicio"] + 0.5)["carta"]["con"] == "Padre"
    assert objetos(c, d["inicio"] + 1.1)["carta"]["con"] == "Carlos"
    destino, peso = manos(c, "Padre", d["inicio"] + 1.0)["R"]
    assert peso == pytest.approx(1.0) and destino[0] > 1.0           # toward Carlos, at the barometer (x 2)


def test_postura_se_mantiene_sin_ocupar_y_se_quita(reparto, decorado):
    texto = ("= T  decorado: prueba\n@ Padre sentado butaca · Carlos de-pie ante-mesa\n[P1 general]\n"
             "> Padre: postura cabeza-baja\n> Padre: mirar Carlos 1\n~ 3\n> Padre: postura ninguna\n~ 1\n")
    c = calcular(leer(texto, "x.txt"), reparto, decorado, voz)
    assert not c["avisos"]                                            # the posture does not keep the Father busy
    poner, quitar = [a for a in c["acciones"] if a["verbo"] == "postura"]
    assert quitar["inicio"] - poner["inicio"] > 4                     # lasts until removed
    medio = (poner["fin"] + quitar["inicio"]) / 2
    assert canales(c, "Padre", medio)["inclinacion-cabeza"] > 15       # head down (35°) minus the look at Carlos, who is higher
    assert abs(canales(c, "Padre", quitar["fin"] + 0.5)["inclinacion-cabeza"]) < 15


def test_postura_con_manos_lleva_las_manos_por_ik(reparto, decorado):
    texto = "= T  decorado: prueba\n@ Carlos de-pie ante-mesa\n[P1 general]\n> Carlos: postura brazos-cruzados\n~ 3\n"
    c = calcular(leer(texto, "x.txt"), reparto, decorado, voz)
    assert manos(c, "Carlos", 2.0)["L"][1] == pytest.approx(1.0)


def test_el_rumbo_dobla_las_esquinas_poco_a_poco():
    ruta = [[0.0, 0.0], [2.0, 0.0], [2.0, 2.0]]                  # toward +X and then toward +Y
    assert rumbo_en_ruta(ruta, 1.0) == pytest.approx(math.pi / 2)
    assert rumbo_en_ruta(ruta, 2.0) == pytest.approx(3 * math.pi / 4)
    assert math.pi / 2 < rumbo_en_ruta(ruta, 1.9) < 3 * math.pi / 4
    assert rumbo_en_ruta(ruta, 3.0) == pytest.approx(math.pi)


def test_quien_tiene_boca_no_cabecea_al_hablar(cal):
    from movimiento import canales
    hablar = next(a for a in cal["acciones"] if a["verbo"] == "hablar")
    t = hablar["inicio"] + 0.15                         # 2.5° · `sin(2π · 1.7 · 0.15)`: clearly visible head bob
    sin_hablar = {**cal, "acciones": [a for a in cal["acciones"] if a is not hablar]}
    persona = hablar["persona"]
    con = canales(cal, persona, t)["inclinacion-cabeza"]
    boca = canales(cal, persona, t, con_boca=True)["inclinacion-cabeza"]
    assert con != pytest.approx(boca)
    assert boca == pytest.approx(canales(sin_hablar, persona, t)["inclinacion-cabeza"])


def test_atrezo_en():
    from movimiento import atrezo_en
    c = {"atrezo": [{"estado": "a", "inicio": 0.0}, {"estado": "b", "inicio": 2.0}]}
    assert [atrezo_en(c, t) for t in (0.0, 1.9, 2.0, 9.0)] == ["a", "a", "b", "b"]
    assert atrezo_en({"atrezo": [{"estado": "b", "inicio": 3.0}]}, 1.0) == "b"     # before the first one, the first one
    assert atrezo_en({}, 1.0) is None


def test_formas_objeto(reparto, decorado):
    from movimiento import formas_objeto
    c = calcular(leer("= T  decorado: prueba\n@ Padre de-pie ante-mesa\n[P1 general]\n"
                      "> Padre: coger carta; quieto 1; dejar carta mesa; quieto 1; coger carta\n", "x.txt", "I-2"),
                 reparto, decorado, voz)
    f = formas_objeto(c, "carta")
    assert f[0] == "reposo" and "mano" in f and f[-1] == "mano"
    primera_mano, dejada = f.index("mano"), f.index("dejado")
    assert primera_mano < dejada and "reposo" not in f[primera_mano:]


def test_prendas_de_gestos_y_posturas(reparto, decorado):
    from movimiento import prendas
    c = calcular(leer("= T  decorado: prueba\n@ Padre de-pie ante-mesa · Carlos de-pie barometro\n[P1 general]\n"
                      "& Carlos: postura coser\n> Padre: quieto 1; gesto doblar-ropa 2\n", "x.txt", "I-2"),
                 reparto, decorado, voz)
    gesto = next(a for a in c["acciones"] if a["verbo"] == "gesto")
    assert prendas(c, "Padre", gesto["inicio"] - 0.5) == []
    assert prendas(c, "Padre", gesto["inicio"] + 1.0) == ["camisa doblándose"]
    assert prendas(c, "Carlos", 2.0) == ["camisa cosiéndose"]


def test_doblar_ropa_mueve_las_manos(reparto, decorado):
    c = calcular(leer("= T  decorado: prueba\n@ Padre de-pie ante-mesa\n[P1 general]\n> Padre: gesto doblar-ropa 4\n",
                      "x.txt", "I-2"), reparto, decorado, voz)
    g = next(a for a in c["acciones"] if a["verbo"] == "gesto")
    def mano(fr, lado):
        return manos(c, "Padre", g["inicio"] + fr * (g["fin"] - g["inicio"]))[lado][0]
    assert math.dist(mano(0.15, "R"), mano(0.62, "R")) > 0.2          # from lifting to resting on the table
    assert math.dist(mano(0.25, "R"), mano(0.35, "R")) > 0.1          # the shake
    assert mano(0.15, "R")[2] > mano(0.62, "R")[2] + 0.2


def test_coser_va_y_viene(reparto, decorado):
    from poses import GESTOS
    c = calcular(leer("= T  decorado: prueba\n@ Padre sentado butaca\n[P1 general]\n& Padre: postura coser\n~ 8\n",
                      "x.txt", "I-2"), reparto, decorado, voz)
    ciclo = GESTOS["coser"]["ciclo"]
    t0 = 2 * ciclo                                      # phase 0 (the posture starts at 0); at half cycle, the other end
    r = lambda t: manos(c, "Padre", t)["R"][0]          # noqa: E731
    l = lambda t: manos(c, "Padre", t)["L"][0]          # noqa: E731
    assert math.dist(r(t0), r(t0 + ciclo)) < 0.01 and math.dist(r(t0), r(t0 + ciclo / 2)) > 0.08
    assert math.dist(l(t0), l(t0 + ciclo / 2)) < 0.01


def test_coger_manda_sobre_la_trayectoria(reparto, decorado):
    c = calcular(leer("= T  decorado: prueba\n@ Padre de-pie ante-mesa\n[P1 general]\n& Padre: gesto doblar-ropa 4\n"
                      "> Padre: coger carta\n", "x.txt", "I-2"), reparto, decorado, voz)
    coger = next(a for a in c["acciones"] if a["verbo"] == "coger")
    t = (coger["inicio"] + coger["fin"]) / 2
    destino = manos(c, "Padre", t)["R"][0]
    assert math.dist(destino, coger["args"]["pos"]) < 1e-6
