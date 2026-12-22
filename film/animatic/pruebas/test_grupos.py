import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "personas"))

from grupos import destino  # noqa: E402

HUESOS = {"spine", "spine.001", "spine.006", "upper_arm.L", "forearm.L", "thigh.R", "shin.R"}


def test_hueso_del_metarig_se_queda():
    assert destino("spine.001", HUESOS) == "spine.001"
    assert destino("upper_arm.L", HUESOS) == "upper_arm.L"


def test_def_de_rig_generado_va_a_su_hueso():
    assert destino("DEF-upper_arm.L.001", HUESOS) == "upper_arm.L"
    assert destino("DEF-forearm.L.001", HUESOS) == "forearm.L"
    assert destino("DEF-shin.R.001", HUESOS) == "shin.R"
    assert destino("DEF-thigh.R", HUESOS) == "thigh.R"


def test_ojos_van_a_la_cabeza():
    assert destino("DEF-eye_master.L", HUESOS) == "spine.006"
    assert destino("DEF-eye_iris.R", HUESOS) == "spine.006"


def test_grupos_que_no_son_de_huesos_no_se_tocan():
    assert destino("HelperGeometry", HUESOS) is None
    assert destino("Delete_Dress", HUESOS) is None


def test_def_desconocido_es_un_error():
    with pytest.raises(ValueError, match="DEF-cola"):
        destino("DEF-cola", HUESOS)
