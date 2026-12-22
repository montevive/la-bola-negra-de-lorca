import math

from calendario import calcular
from escaleta import leer


def voz(_):
    return [{"audio": "voces/x.mp3", "recorte": 0.0, "duracion": 1.0}]


def cal(texto, reparto, decorado):
    return calcular(leer(texto, "x.txt", "I-2"), reparto, decorado, voz)


def destino(c, persona):
    return [a for a in c["acciones"] if a["persona"] == persona and a["verbo"] == "andar"][-1]["args"]["ruta"][-1]


def test_marca_ocupada_se_aparta(reparto, decorado):
    c = cal("= T  decorado: prueba\n@ Padre de-pie ante-mesa · Carlos fuera puerta\n[P1 general]\n"
            "> Carlos: entrar puerta; andar ante-mesa\n", reparto, decorado)
    assert math.dist(destino(c, "Carlos"), (0.0, -1.0)) >= 0.45


def test_quien_anda_rodea_a_quien_esta_quieto(reparto, decorado):
    c = cal("= T  decorado: prueba\n@ Padre de-pie ante-mesa · Carlos fuera puerta\n[P1 general]\n"
            "> Carlos: entrar puerta; andar barometro\n", reparto, decorado)      # in a straight line it would pass 0.5 m from the Father
    ruta = [a for a in c["acciones"] if a["persona"] == "Carlos" and a["verbo"] == "andar"][-1]["args"]["ruta"]

    def al_segmento(p, a, b):
        ax, ay, bx, by = *a, *b
        dx, dy = bx - ax, by - ay
        k = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / ((dx * dx + dy * dy) or 1)))
        return math.dist(p, (ax + k * dx, ay + k * dy))
    assert min(al_segmento((0.0, -1.0), u, w) for u, w in zip(ruta, ruta[1:])) >= 0.52


def test_asiento_ocupado_solo_avisa(reparto, decorado):
    c = cal("= T  decorado: prueba\n@ Padre sentado butaca · Carlos fuera puerta\n[P1 general]\n"
            "> Carlos: entrar puerta; andar butaca\n", reparto, decorado)
    assert any("butaca" in a and "ya hay alguien" in a for a in c["avisos"])


def test_cercanos(reparto, decorado):
    import choques
    juntos = cal("= T  decorado: prueba\n@ Padre de-pie ante-mesa · Carlos de-pie ante-mesa\n[P1 general]\n~ 2\n", reparto, decorado)
    lejos = cal("= T  decorado: prueba\n@ Padre de-pie ante-mesa · Carlos de-pie barometro\n[P1 general]\n~ 2\n", reparto, decorado)
    hallados = choques.cercanos(juntos)
    assert len(hallados) == 1 and {hallados[0]["a"], hallados[0]["b"]} == {"Padre", "Carlos"} and hallados[0]["minimo"] < 0.1
    assert hallados[0]["plano"] == 1
    assert choques.cercanos(lejos) == []


def test_marca_cercana_con_otro_en_otra_marca_no_esta_ocupada(reparto, decorado):
    from decorado import Marca
    decorado.marcas["junto-mesa"] = Marca("junto-mesa", (0.46, -1.0, 0.0), math.pi, None, False)   # 0.46 m from ante-mesa
    c = cal("= T  decorado: prueba\n@ Padre de-pie ante-mesa · Carlos fuera puerta\n[P1 general]\n"
            "> Carlos: entrar puerta; andar junto-mesa\n", reparto, decorado)
    assert math.dist(destino(c, "Carlos"), (0.46, -1.0)) < 0.01           # goes to its own mark: the Father is at a different one
    assert not any("ya hay alguien" in a for a in c["avisos"])
