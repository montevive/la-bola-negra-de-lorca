import os
from pathlib import Path

import pytest

from agente_lorca import perfil
from tests.conftest import PERFIL


def test_sanear_quita_lo_posterior_a_julio_de_1936():
    saneado = perfil.sanear(PERFIL)
    assert perfil.anacronismos(saneado) == []
    assert "Muerte" not in saneado
    assert "(1929-1930)" in saneado
    assert "llenar de muertos" not in saneado
    assert "En julio vuelve a Granada" in saneado
    assert "## 6. Lorca y *La bola negra*" not in saneado
    assert "## 7. Claves de su manera de escribir" in saneado
    assert "Un resumen práctico" not in saneado


def test_pérez_guerra_no_es_la_guerra():
    saneado = perfil.sanear(PERFIL)
    assert "Pérez Guerra" in saneado
    assert perfil.anacronismos("Escribió con Ernesto Pérez Guerra.") == []
    assert perfil.anacronismos("Antes de la guerra.") != []


def test_cargar_rechaza_un_perfil_con_anacronismos(tmp_path):
    ruta = tmp_path / "perfil.md"
    ruta.write_text("Lo asesinaron en 1936.\n")
    with pytest.raises(RuntimeError):
        perfil.cargar(ruta)


@pytest.mark.skipif(not os.environ.get("LORCA_DATOS_REAL"), reason="necesita LORCA_DATOS_REAL con el perfil completo")
def test_el_perfil_real_queda_limpio():
    real = Path(os.environ["LORCA_DATOS_REAL"]) / "analisis" / "perfil-federico-garcia-lorca.md"
    assert perfil.anacronismos(perfil.sanear(real.read_text())) == []
