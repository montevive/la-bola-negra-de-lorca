import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pruebas" / "modelos"))
from metrica import versos  # noqa: E402


def test_versos_no_cuenta_el_adorno_entre_poemas():
    assert versos("Canción\n\nLa higuera,\nes de la noche.\n\n…oooOOOooo…\n") == ["La higuera,", "es de la noche."]
