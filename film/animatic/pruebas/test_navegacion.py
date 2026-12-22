import math

import pytest

from navegacion import RADIO, camino, cruza, distancia, ensanchar

MESA = [[-1.0, -0.5], [1.0, -0.5], [1.0, 0.5], [-1.0, 0.5]]      # 2 × 1 m at the origin


def largo(ruta):
    return sum(math.dist(u, w) for u, w in zip(ruta, ruta[1:]))


def libre(ruta, obstaculos, radio=RADIO - 0.01):
    return not any(cruza(u, w, ensanchar(o, radio)) for u, w in zip(ruta, ruta[1:]) for o in obstaculos)


def test_distancia_a_un_poligono():
    assert distancia((0.0, 0.0), MESA) == 0.0
    assert distancia((0.0, 1.5), MESA) == pytest.approx(1.0)
    assert distancia((2.0, 1.5), MESA) == pytest.approx(math.hypot(1.0, 1.0))


def test_cruza_solo_si_entra_en_el_interior():
    assert cruza((-2.0, 0.0), (2.0, 0.0), MESA)
    assert not cruza((-2.0, 1.0), (2.0, 1.0), MESA)
    assert not cruza((-2.0, 0.5), (2.0, 0.5), MESA)          # grazing the edge is not crossing


def test_sin_obstaculos_en_medio_va_recto():
    assert camino((-2.0, 2.0), (2.0, 2.0), [MESA]) == [[-2.0, 2.0], [2.0, 2.0]]


def test_rodea_la_mesa_sin_tocarla():
    ruta = camino((0.0, -2.0), (0.0, 2.0), [MESA])
    assert ruta[0] == [0.0, -2.0] and ruta[-1] == [0.0, 2.0]
    assert len(ruta) > 2 and libre(ruta, [MESA])
    assert largo(ruta) < 4.0 + 2 * (1.0 + RADIO) + 0.5          # around the short side, not a full loop


def test_un_extremo_dentro_de_un_obstaculo_lo_ignora():
    silla = [[2.0, -0.2], [2.4, -0.2], [2.4, 0.2], [2.0, 0.2]]
    ruta = camino((2.2, 0.0), (4.0, 0.0), [silla, MESA])        # get up from the chair and leave
    assert ruta == [[2.2, 0.0], [4.0, 0.0]]


def test_un_extremo_pegado_a_la_mesa_estrecha_el_margen():
    ante_mesa = (0.0, -0.6)                                      # 10 cm from the tabletop, inside the margin of 25
    ruta = camino((3.0, -0.6), ante_mesa, [MESA])
    assert ruta[-1] == [0.0, -0.6] and libre(ruta, [MESA], radio=0.09)


def test_encerrado_no_hay_camino():
    paredes = [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]] for x0, y0, x1, y1 in
               [(-3.2, -3.2, 3.2, -3.0), (-3.2, 3.0, 3.2, 3.2), (-3.2, -3.0, -3.0, 3.0), (3.0, -3.0, 3.2, 3.0)]]
    assert camino((0.0, 0.0), (5.0, 0.0), paredes) is None
    assert camino((0.0, 0.0), (1.0, 1.0), paredes) == [[0.0, 0.0], [1.0, 1.0]]


def test_un_paso_estrecho_se_cruza_con_menos_margen():
    izquierda = [[-2.0, -0.5], [-0.2, -0.5], [-0.2, 0.5], [-2.0, 0.5]]
    derecha = [[0.2, -0.5], [2.0, -0.5], [2.0, 0.5], [0.2, 0.5]]        # 40 cm between the two: less than a body
    ruta = camino((0.0, -1.5), (0.0, 1.5), [izquierda, derecha])
    assert ruta is not None and largo(ruta) < 3.2                        # through the gap, not 2 m around
    assert libre(ruta, [izquierda, derecha], radio=0.1)
