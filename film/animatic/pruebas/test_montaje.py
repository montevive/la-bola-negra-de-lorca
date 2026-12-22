from pathlib import Path

import numpy as np
import pytest
import soundfile

from montaje import SR, mezcla, planos_md, sobreimpresion, subtitulo_en

CAL = {
    "cuadro": "I-2", "titulo": "I.2 Despacho", "duracion": 4.0,
    "planos": [{"n": 1, "camara": "general", "inicio": 0.0, "fin": 2.0}, {"n": 4, "camara": "padre", "inicio": 2.0, "fin": 4.0}],
    "replicas": [{"nombre": "PADRE", "texto": "Adelante.", "inicio": 1.0, "fin": 1.8, "off": False,
                  "voces": [{"audio": "voces/a.wav", "recorte": 0.2, "duracion": 0.8}]},
                 {"nombre": "VOZ DE LORENZO", "texto": "Cierra | que entra frío.", "inicio": 2.5, "fin": 3.3, "off": True,
                  "voces": [{"audio": "voces/a.wav", "recorte": 0.2, "duracion": 0.8}]}],
    "acciones": [{"persona": "Carlos", "verbo": "andar", "nombres": {"marca": "ante-mesa"}, "inicio": 0.5, "fin": 1.5, "auto": False},
                 {"persona": "Carlos", "verbo": "mirar", "nombres": {"objetivo": "Padre"}, "inicio": 1.0, "fin": 1.5, "auto": True}],
    "efectos": [],
}


@pytest.fixture
def raiz(tmp_path):
    (tmp_path / "voces").mkdir()
    t = np.arange(int(0.8 * SR)) / SR
    x = np.concatenate([np.zeros(int(0.2 * SR)), 0.3 * np.sin(2 * np.pi * 300 * t)]).astype(np.float32)
    soundfile.write(tmp_path / "voces" / "a.wav", x, SR)
    return tmp_path


def test_subtitulos_y_sobreimpresion():
    assert subtitulo_en(CAL, 0.5) is None
    assert subtitulo_en(CAL, 1.2) == "PADRE: Adelante."
    assert subtitulo_en(CAL, 1.9) == "PADRE: Adelante."          # stays 0.25 s after the voice
    assert sobreimpresion(CAL, 0.0) == "I.2 · P1 · 00:00"
    assert sobreimpresion(CAL, 3.0) == "I.2 · P4 · 00:03"


def test_mezcla_coloca_la_voz_recortada_en_su_sitio_y_la_off_mas_baja(raiz):
    pista = mezcla(CAL, raiz)
    assert len(pista) == 4 * SR
    sonando = np.nonzero(np.abs(pista[: 2 * SR]) > 0.01)[0]
    assert sonando[0] / SR == pytest.approx(1.0, abs=0.03)
    cerca = np.sqrt(np.mean(pista[int(1.1 * SR):int(1.7 * SR)] ** 2))
    lejos = np.sqrt(np.mean(pista[int(2.6 * SR):int(3.2 * SR)] ** 2))
    assert lejos < cerca * 0.6


def test_planos_md():
    texto = planos_md([CAL])
    assert "## I.2 I.2 Despacho" not in texto and "## I.2 Despacho" in texto
    assert "| P1 | general | 00:00 | 2.0 s | PADRE: Adelante. | Carlos: andar ante-mesa | [I-2-P01.png](I-2-P01.png) |" in texto
    assert "Cierra \\| que entra frío." in texto
    assert "mirar Padre" not in texto                               # the automatic ones are not listed


def test_fuente_que_exista_en_cada_maquina(tmp_path):
    import montaje
    otra = tmp_path / "otra.ttf"
    otra.write_bytes(b"")
    assert montaje.primera_que_exista(["/no/existe.ttc", str(otra)]) == str(otra)
    for rutas, elegida in ((montaje.FUENTES, montaje.FUENTE), (montaje.FUENTES_TITULO, montaje.FUENTE_TITULO)):
        # fonts-dejavu-core, which comes with ffmpeg on Debian: it has no italics
        assert {Path(r).name for r in rutas} & {"DejaVuSans.ttf", "DejaVuSerif.ttf"}
        if not any(Path(r).exists() for r in rutas):
            pytest.skip("esta máquina no tiene ninguna de las fuentes de montaje.py")
        assert Path(elegida).exists()
