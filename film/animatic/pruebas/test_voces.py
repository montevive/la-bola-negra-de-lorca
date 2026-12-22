import numpy as np
import pytest
import soundfile

from escaleta import leer
from reparto import Personaje, Reparto
from voces import Indice, huella, medir, parametros, pendientes, peticiones, registrar, solicitud

ESC = """= T  decorado: prueba
@ Padre sentado butaca
[P1 general]
PADRE. *(Despacio.)* Ninguna.
PADRE. {bajo, lento, off} Ninguna.
PADRE. Ninguna.
LOS ESQUIADORES. *(Desde fuera, lejos.)* ¡Lorenzo! ¿El domingo?
"""


@pytest.fixture
def reparto_coro():
    return Reparto({
        "Padre": Personaje("Padre", {"tipo": "element", "id": "p"}),
        "Esquiadores": Personaje("Esquiadores", alias=["LOS ESQUIADORES"], coro=["Esquiador primero", "Esquiador segundo"]),
        "Esquiador primero": Personaje("Esquiador primero", {"tipo": "preset", "id": "e1"}),
        "Esquiador segundo": Personaje("Esquiador segundo", {"tipo": "preset", "id": "e2"}),
    })


def test_parametros_ignoran_off_y_libre():
    assert parametros({"bajo": True, "lento": True, "off": True, "libre": True}) == {"loudness_rate": -40, "speech_rate": -25}


def test_huella_cambia_con_texto_voz_ajustes_y_toma():
    base = huella("Padre", "No.", {"tipo": "element", "id": "p"}, {}, 1)
    assert len(base) == 20
    assert base == huella("Padre", "No.", {"id": "p", "tipo": "element"}, {}, 1)
    otras = [huella("Padre", "Sí.", {"tipo": "element", "id": "p"}, {}, 1),
             huella("Padre", "No.", {"tipo": "element", "id": "q"}, {}, 1),
             huella("Padre", "No.", {"tipo": "element", "id": "p"}, {"speech_rate": -25}, 1),
             huella("Padre", "No.", {"tipo": "element", "id": "p"}, {}, 2)]
    assert base not in otras and len(set(otras)) == 4


def test_peticiones_quitan_acotaciones_y_reparten_el_coro(reparto_coro):
    lista = peticiones(leer(ESC, cuadro="I-2"), reparto_coro)
    assert [p.texto for p in lista] == ["Ninguna."] * 3 + ["¡Lorenzo! ¿El domingo?"] * 2
    assert lista[0].huella == lista[2].huella != lista[1].huella
    assert [p.personaje for p in lista[3:]] == ["Esquiador primero", "Esquiador segundo"]
    assert (lista[3].voice_type, lista[3].voice_id, lista[3].cuadro, lista[3].linea) == ("preset", "e1", "I-2", 7)


def test_solicitud_para_higgsfield(reparto_coro):
    reparto_coro.personajes["Esquiador segundo"].voz = {"tipo": "referencia", "id": "m2"}
    lista = peticiones(leer(ESC, cuadro="I-2"), reparto_coro)
    assert solicitud(lista[1]) == {"model": "seed_audio", "format": "mp3", "prompt": "Ninguna.",
                                   "voice_type": "element", "voice_id": "p", "loudness_rate": -40, "speech_rate": -25}
    assert solicitud(lista[4]) == {"model": "seed_audio", "format": "mp3", "prompt": "¡Lorenzo! ¿El domingo?",
                                   "medias": [{"role": "audio_references", "value": "m2"}]}


def test_falta_voz(reparto_coro):
    reparto_coro.personajes["Padre"].voz = None
    with pytest.raises(ValueError, match="casting"):
        peticiones(leer(ESC), reparto_coro)


def tono(ruta, silencio_antes=0.5, sonido=1.0, silencio_despues=0.7, sr=44100):
    t = np.arange(int(sonido * sr)) / sr
    x = np.concatenate([np.zeros(int(silencio_antes * sr)), 0.3 * np.sin(2 * np.pi * 440 * t), np.zeros(int(silencio_despues * sr))])
    soundfile.write(ruta, x.astype(np.float32), sr)


def test_medir_recorta_los_silencios(tmp_path):
    tono(tmp_path / "a.wav")
    inicio, duracion = medir(tmp_path / "a.wav")
    assert inicio == pytest.approx(0.5, abs=0.06) and duracion == pytest.approx(1.0, abs=0.08)


def test_registrar_y_pendientes(tmp_path, reparto_coro):
    carpeta = tmp_path / "voces"
    lista = peticiones(leer(ESC), reparto_coro)
    assert len(pendientes(lista, Indice(carpeta))) == 4          # «Ninguna.» without nuances appears twice: one is requested
    tono(tmp_path / "a.wav")
    entrada = registrar(carpeta, lista[0].huella, str(tmp_path / "a.wav"), {"personaje": "Padre", "texto": "Ninguna."}, "trabajo-1")
    assert (carpeta / f"{lista[0].huella}.mp3").exists() and entrada["trabajo"] == "trabajo-1"
    indice = Indice(carpeta)
    assert lista[0].huella in indice and indice[lista[0].huella]["audio"] == f"voces/{lista[0].huella}.mp3"
    assert len(pendientes(lista, indice)) == 3


def test_revisar_recorta_la_cola_y_marca_las_tomas_dudosas(tmp_path):
    from voces import revisar
    carpeta = tmp_path / "voces"
    carpeta.mkdir()
    indice = Indice(carpeta)
    indice.datos = {"a": {"recorte": 0.5, "duracion": 3.0, "texto": "¿Alguna mujer?"},
                    "b": {"recorte": 0.0, "duracion": 1.9, "texto": "Baja."},
                    "c": {"recorte": 0.2, "duracion": 0.5, "texto": "No.", "oido": "No. No.", "similitud": 0.5}}
    indice.guardar()
    for h in "abc":
        (carpeta / f"{h}.mp3").write_bytes(b"")
    oidos = {"a": ("¿Alguna mujer?", 1.04), "b": ("Baja... Baja...", 1.64)}
    vistas = []

    def transcribir(ruta):
        vistas.append(ruta.stem)
        return oidos[ruta.stem]

    dudosas = revisar(carpeta, transcribir)
    assert vistas == ["a", "b"]                                       # «c» was already checked
    datos = Indice(carpeta).datos
    assert datos["a"]["duracion"] == pytest.approx(1.04 + 0.15 - 0.5)  # the tail after the last word is cut
    assert datos["a"]["similitud"] == pytest.approx(1.0)
    assert datos["b"]["duracion"] == pytest.approx(1.64 + 0.15)
    # it only reports what it has listened to now: «c» was reported back then (and may no longer be used)
    assert [d["huella"] for d in dudosas] == ["b"] and dudosas[0]["oido"] == "Baja... Baja..."


def test_revisar_no_se_fia_de_un_final_anterior_al_comienzo(tmp_path):
    from voces import revisar
    carpeta = tmp_path / "voces"
    carpeta.mkdir()
    indice = Indice(carpeta)
    indice.datos = {"a": {"recorte": 1.4, "duracion": 0.45, "texto": "Baja."}}
    indice.guardar()
    (carpeta / "a.mp3").write_bytes(b"")
    revisar(carpeta, lambda ruta: ("Baja", 1.2))              # Whisper misplaces an isolated word
    assert Indice(carpeta).datos["a"]["duracion"] == pytest.approx(0.45)


def test_acortar_pausas_deja_las_largas_en_su_justa_medida(tmp_path):
    from voces import acortar_pausas, medir
    sr = 44100
    t = np.arange(int(0.6 * sr)) / sr
    voz = 0.3 * np.sin(2 * np.pi * 220 * t)
    hueco_largo, hueco_corto = np.zeros(int(2.0 * sr)), np.zeros(int(0.4 * sr))
    soundfile.write(tmp_path / "a.wav", np.concatenate([voz, hueco_largo, voz, hueco_corto, voz]), sr)
    quitado = acortar_pausas(tmp_path / "a.wav", mas_de=0.6, deja=0.45)
    _inicio, duracion = medir(tmp_path / "a.wav")
    assert quitado == pytest.approx(1.55, abs=0.08)                     # the 2 s gap ends up at 0.45
    assert duracion == pytest.approx(0.6 * 3 + 0.45 + 0.4, abs=0.1)      # the 0.4 s one is left alone
