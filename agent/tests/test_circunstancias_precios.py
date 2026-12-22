from datetime import date

import pytest

from agente_lorca import circunstancias, precios
from agente_lorca.config import leer_toml


@pytest.fixture
def calendario() -> dict:
    return leer_toml("calendario.toml")


def test_markov_suma_uno(cfg):
    for tipo, fila in cfg.markov.items():
        assert sum(fila.values()) == pytest.approx(1.0), tipo
        assert set(fila) | set(circunstancias.EN_INVIERNO.values()) == set(cfg.cupos)


def test_reproducible(cfg, calendario):
    a = circunstancias.generar(cfg, calendario, 7, "trabajo", {})
    b = circunstancias.generar(cfg, calendario, 7, "trabajo", {})
    assert a == b


def test_anclas(cfg, calendario):
    primero = circunstancias.generar(cfg, calendario, 1, None, {})
    assert primero["fecha"] == "1936-07-14" and primero["tipo"] == "visitas"
    assert {"padre", "madre", "concha"} <= set(primero["presentes"])
    assert any("teléfono" in s for s in primero["sucesos"])
    santo = circunstancias.generar(cfg, calendario, 5, "trabajo", {})
    assert santo["fecha"] == "1936-07-18" and any("san Federico" in s for s in santo["sucesos"])
    fuera = circunstancias.generar(cfg, calendario, 3, "visitas", {})
    assert fuera["tipo"] == "fuera" and not fuera["escritorio"] and fuera["cupo"] == 0


def _dia(cfg, fecha: date) -> int:
    return (fecha - cfg.fecha_inicio).days + 1


def test_dos_anos_con_estaciones(cfg, calendario):
    assert len(calendario["tiempo"]) == 12
    nochebuena = _dia(cfg, date(1936, 12, 24))
    assert any("Nochebuena" in s for s in circunstancias.generar(cfg, calendario, nochebuena, "trabajo", {})["sucesos"])
    assert any("Nochebuena" in s for s in circunstancias.generar(cfg, calendario, nochebuena + 365, "trabajo", {})["sucesos"])
    santo = circunstancias.generar(cfg, calendario, _dia(cfg, date(1937, 7, 18)), "trabajo", {})
    assert any("san Federico" in s for s in santo["sucesos"])
    santiago = circunstancias.generar(cfg, calendario, _dia(cfg, date(1937, 7, 25)), "trabajo", {})
    assert not any("Isabel" in s for s in santiago["sucesos"])
    enero = _dia(cfg, date(1937, 1, 7))
    tipos = {circunstancias.generar(cfg, calendario, n, "frio", {})["tipo"] for n in range(enero, enero + 40)}
    assert "calor" not in tipos and "frio" in tipos
    assert circunstancias.generar(cfg, calendario, _dia(cfg, date(1937, 7, 20)), "frio", {})["tipo"] != "frio"


def test_ultimo_dia(cfg, calendario):
    cfg.limites["max_dias"] = 10
    ultimo = circunstancias.generar(cfg, calendario, 10, "trabajo", {})
    assert ultimo["ultimo_dia"] and any("Xirgu" in s for s in ultimo["sucesos"])


def test_sucesos_no_se_repiten_seguidos(cfg, calendario):
    cfg.simulacion["probabilidad_suceso"] = 1.0
    recientes: dict = {}
    vistos = []
    for n in range(30, 45):
        c = circunstancias.generar(cfg, calendario, n, "trabajo", recientes)
        vistos.append(c["sucesos"][-1])
    assert len(vistos) == len(set(vistos))


def test_precios():
    usd, tokens = precios.coste({
        "input_tokens": 1_000_000, "output_tokens": 100_000, "cache_read_input_tokens": 1_000_000,
        "cache_creation_input_tokens": 300_000, "cache_creation": {"ephemeral_5m_input_tokens": 100_000, "ephemeral_1h_input_tokens": 200_000},
    }, "claude-sonnet-5-5")
    assert usd == pytest.approx(2.0 + 1.0 + 0.1 + 0.25 + 0.8)
    assert tokens["cache_1h"] == 200_000
    con_fallback, _ = precios.coste({"iterations": [
        {"type": "message", "input_tokens": 1_000_000, "model": "claude-sonnet-5-5"},
        {"type": "fallback_message", "output_tokens": 1_000_000, "model": "claude-sonnet-5"},
    ]}, "claude-sonnet-5-5")
    assert con_fallback == pytest.approx(12.0)
