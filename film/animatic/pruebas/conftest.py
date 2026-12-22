"""Adds the animatic folder to the import path of the tests."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import math

import pytest


@pytest.fixture
def decorado():
    from decorado import Decorado, Marca
    return Decorado("prueba", {
        "butaca": Marca("butaca", (0.0, 1.0, 0.0), 0.0, 0.48, False),
        "ante-mesa": Marca("ante-mesa", (0.0, -1.0, 0.0), math.pi, None, False),
        "barometro": Marca("barometro", (2.0, 0.0, 0.0), math.pi / 2, None, False),
        "puerta": Marca("puerta", (-2.0, -2.0, 0.0), math.pi, None, True),
        "mesa": Marca("mesa", (0.0, 0.5, 0.78), 0.0, None, False),
        "ventanita": Marca("ventanita", (1.0, 2.0, 3.4), 0.0, None, True),       # door on an upper floor
    }, {"general": {"lente": 28}, "padre": {"lente": 50}},
        {"carta": {"pos": [0.0, 0.5, 0.79], "movil": True}, "barómetro": {"pos": [2.4, 0.0, 1.6], "movil": False}},
        ["tarde"])


@pytest.fixture
def reparto():
    from reparto import Personaje, Reparto
    return Reparto({
        "Padre": Personaje("Padre", {"tipo": "element", "id": "p"}, estatura=1.78),
        "Carlos": Personaje("Carlos", {"tipo": "element", "id": "c"}),
        "Criado": Personaje("Criado", None),
    })
