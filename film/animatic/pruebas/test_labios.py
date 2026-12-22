import pytest

import labios


@pytest.mark.parametrize("palabra, esperado", [
    ("cielo", ["θ", "i", "e", "l", "o"]), ("guerra", ["g", "e", "rr", "a"]), ("pingüino", ["p", "i", "n", "g", "u", "i", "n", "o"]),
    ("hijo", ["i", "x", "o"]), ("llave", ["y", "a", "b", "e"]), ("queso", ["k", "e", "s", "o"]),
    ("jersey", ["x", "e", "r", "s", "e", "i"]), ("chico", ["ch", "i", "k", "o"]), ("reloj", ["rr", "e", "l", "o", "x"]),
    ("acción", ["a", "k", "θ", "i", "o", "n"]), ("día", ["d", "i", "a"]), ("y", ["i"]), ("mamá", ["m", "a", "m", "a"]),
    ("gente", ["x", "e", "n", "t", "e"]), ("zapato", ["θ", "a", "p", "a", "t", "o"]),
])
def test_fonemas(palabra, esperado):
    assert labios.fonemas(palabra) == esperado


def test_palabras_sin_signos_ni_mayusculas():
    assert labios.palabras_de("¿Hasta junio va a estar?") == ["hasta", "junio", "va", "a", "estar"]
    assert labios.palabras_de("Mamá. Lo del diván…") == ["mamá", "lo", "del", "diván"]


def test_bocas():
    assert [labios.visema(f) for f in ("a", "e", "i", "o", "u")] == ["a", "e", "i", "o", "u"]
    assert {labios.visema(f) for f in ("p", "b", "m")} == {"mbp"}
    assert labios.visema("f") == "f"
    assert {labios.visema(f) for f in ("t", "s", "θ", "rr", "x", "ch", "y", "ñ", "l", "k")} == {"cons"}
    assert labios.BOCAS == ("reposo", "a", "e", "i", "o", "u", "mbp", "f", "cons")


import numpy as np
import soundfile


def test_tramos_casan_con_whisper():
    t, aviso = labios.tramos("Seis camisas.", [("Seis", 0.1, 0.4), ("camisas.", 0.5, 1.0)], 1.2)
    assert t == [("seis", 0.1, 0.4), ("camisas", 0.5, 1.0)] and not aviso


def test_tramos_que_no_casan_se_reparten_y_avisan():
    t, aviso = labios.tramos("Uno dos.", [("Unodos", 0.2, 1.0)], 1.5)
    assert aviso and [w for w, *_ in t] == ["uno", "dos"]
    assert t[0][1] == pytest.approx(0.2) and t[-1][2] == pytest.approx(1.0) and t[0][2] == pytest.approx(0.6)
    t, aviso = labios.tramos("Hola.", [], 0.8)
    assert aviso and t == [("hola", 0.0, 0.8)]


def test_bocas_reparten_la_palabra_vocales_mas_largas():
    b = labios.bocas_por_fotograma([("mamá", 0.0, 0.5)], 12)
    assert b[0] == b[1] == "mbp" and b[3] == "a" and b[6] == b[7] == "mbp" and b[10] == "a"


def test_silencio_largo_vuelve_a_reposo_y_corto_sostiene():
    b = labios.bocas_por_fotograma([("sí", 0.0, 0.2), ("no", 0.6, 0.8)], 24)
    assert b[8] == "reposo" and b[12] == "reposo"
    b = labios.bocas_por_fotograma([("sí", 0.0, 0.2), ("no", 0.3, 0.5)], 24)
    assert b[6] == "i"


def test_energia(tmp_path):
    sr = 16000
    sonido = np.concatenate([np.zeros(sr // 2), 0.5 * np.sin(np.linspace(0, 440 * 2 * np.pi, sr // 2))]).astype(np.float32)
    soundfile.write(tmp_path / "v.wav", sonido, sr)
    e = labios.energia(tmp_path / "v.wav")
    assert len(e) in (24, 25) and max(e[:10]) < 0.05 and min(e[14:24]) > 0.8


def test_pista_voz_respeta_el_recorte():
    oidas = [("eh", 0.0, 0.4), ("y", 1.0, 1.4)]                  # «eh» falls before the trim: it does not play
    pista, aviso = labios.pista_voz("Y.", oidas, [1.0] * 100, recorte=1.0, duracion=0.5, inicio=2.0, n=120)
    assert not aviso and set(pista) == {"i"}
    activos = [f for f, v in enumerate(pista["i"]) if v > 0]
    assert activos and activos[0] >= 48 and activos[-1] <= 60          # plays at 2.0..2.5 s of the scene


def test_calcular_solo_quien_tiene_modelo_y_no_en_off():
    cal = {"duracion": 4.0, "personajes": {"Madre": {"modelo": "personas/madre.blend"}, "Padre": {}},
           "replicas": [
               {"personaje": "Madre", "texto": "Ama.", "inicio": 0.5, "fin": 1.0, "off": False, "linea": 1,
                "voces": [{"audio": "voces/m.mp3", "recorte": 0.0, "duracion": 0.5, "personaje": "Madre"}]},
               {"personaje": "Padre", "texto": "Sí.", "inicio": 1.5, "fin": 2.0, "off": False, "linea": 2,
                "voces": [{"audio": "voces/p.mp3", "recorte": 0.0, "duracion": 0.5, "personaje": "Padre"}]},
               {"personaje": "Madre", "texto": "Oye.", "inicio": 3.0, "fin": 3.5, "off": True, "linea": 3,
                "voces": [{"audio": "voces/o.mp3", "recorte": 0.0, "duracion": 0.5, "personaje": "Madre"}]}]}
    oidas = {"voces/m.mp3": [("Ama", 0.0, 0.5)], "voces/p.mp3": [("Sí", 0.0, 0.5)], "voces/o.mp3": [("Oye", 0.0, 0.5)]}
    pesos, avisos = labios.calcular(cal, oidas, lambda audio: [0.9] * 50)
    assert set(pesos) == {"Madre"} and not avisos
    n = round(4.0 * 24) + 1
    assert all(len(s) == n for s in pesos["Madre"].values())
    assert {"a", "mbp"} <= set(pesos["Madre"])
    assert max(pesos["Madre"]["a"][12:25]) > 0.5                        # «ama» between 0.5 and 1.0 s
    assert max(max(s[70:]) for s in pesos["Madre"].values()) == 0       # the off-stage line does not move the mouth


def test_calcular_avisa_si_whisper_no_casa():
    cal = {"duracion": 2.0, "personajes": {"Madre": {"modelo": "m.blend"}},
           "replicas": [{"personaje": "Madre", "texto": "Uno dos.", "inicio": 0.0, "fin": 1.0, "off": False, "linea": 7,
                         "voces": [{"audio": "voces/m.mp3", "recorte": 0.0, "duracion": 1.0, "personaje": "Madre"}]}]}
    pesos, avisos = labios.calcular(cal, {"voces/m.mp3": [("unodos", 0.0, 1.0)]}, lambda audio: [0.9] * 30)
    assert pesos["Madre"] and avisos and "línea 7" in avisos[0] and "Madre" in avisos[0]


def test_oidas_de_usa_la_cache(tmp_path):
    cal = {"personajes": {"Madre": {"modelo": "m.blend"}, "Padre": {}},
           "replicas": [{"personaje": "Madre", "off": False, "voces": [{"audio": "voces/m.mp3", "personaje": "Madre"}]},
                        {"personaje": "Padre", "off": False, "voces": [{"audio": "voces/p.mp3", "personaje": "Padre"}]}]}
    llamadas = []

    def transcribir(rutas):
        llamadas.append([r.name for r in rutas])
        return {r.name: [["hola", 0.1, 0.5]] for r in rutas}
    assert labios.oidas_de(cal, tmp_path, transcribir) == {"voces/m.mp3": [("hola", 0.1, 0.5)]}
    assert llamadas == [["m.mp3"]]                       # only those with a model
    assert labios.oidas_de(cal, tmp_path, transcribir) == {"voces/m.mp3": [("hola", 0.1, 0.5)]}
    assert llamadas == [["m.mp3"]]                       # the second time, from the cache
    assert (tmp_path / "voces" / "labios" / "m.json").exists()


def test_transcriptor_sin_maquina_con_gpu_es_el_de_aqui(monkeypatch, capsys):
    import remoto
    monkeypatch.setattr(remoto, "disponible", lambda: False)
    t = labios.transcriptor()
    assert t.__qualname__.startswith("transcriptor_local")
    assert "en esta máquina" in capsys.readouterr().out


def test_palabra_partida_por_el_recorte_conserva_su_boca():
    # Whisper places the word from 0.0 even though the initial silence is trimmed: only the part that plays counts
    pista, _ = labios.pista_voz("Mamá.", [("mamá", 0.0, 1.5)], [1.0] * 100, recorte=1.0, duracion=0.5, inicio=0.0, n=24)
    assert {"mbp", "a"} <= set(pista)
    primero = min(f for serie in pista.values() for f, v in enumerate(serie) if v > 0)
    assert pista["mbp"][primero] > 0                  # starts with the m, not with the last a


def test_m_b_p_cierra_al_menos_dos_fotogramas():
    b = labios.bocas_por_fotograma([("ama", 0.0, 0.2)], 5)
    corridas = [len(list(g)) for k, g in __import__("itertools").groupby(b) if k == "mbp"]
    assert corridas and min(corridas) >= 2


def test_la_m_cierra_del_todo_aunque_se_suavice():
    cal = {"duracion": 1.0, "personajes": {"Madre": {"modelo": "m.blend"}},
           "replicas": [{"personaje": "Madre", "texto": "Ama.", "inicio": 0.0, "fin": 0.5, "off": False, "linea": 1,
                         "voces": [{"audio": "voces/m.mp3", "recorte": 0.0, "duracion": 0.5, "personaje": "Madre"}]}]}
    pesos, _ = labios.calcular(cal, {"voces/m.mp3": [("ama", 0.0, 0.5)]}, lambda a: [0.8] * 30)
    p = pesos["Madre"]
    cierres = [i for i, v in enumerate(p["mbp"]) if v >= 0.99]
    assert cierres, "la m no llega a cerrar"
    assert all(sum(s[i] for b, s in p.items() if b != "mbp") <= 0.01 for i in cierres)   # nothing opens the mouth at the same time
