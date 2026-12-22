import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from ajuste_fino.encargos import SISTEMA, comparte_palabras, generar, pedir_encargo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pruebas" / "modelos"))


class ClienteFalso:
    def __init__(self, respuestas):
        self.respuestas, self.llamadas = list(respuestas), []
        self.messages = self

    def create(self, **kw):
        self.llamadas.append(kw)
        r = self.respuestas.pop(0)
        if isinstance(r, Exception):
            raise r
        return SimpleNamespace(content=[SimpleNamespace(text=r)])


POEMA = "Romance sonámbulo\n\nVerde que te quiero verde.\nVerde viento. Verdes ramas.\nEl barco sobre la mar\ny el caballo en la montaña."


def test_sistema_es_el_de_la_prueba_de_versos():
    import prueba_versos
    assert SISTEMA == prueba_versos.SISTEMA


def test_pedir_encargo_pasa_versos_y_clase():
    cliente = ClienteFalso(["Escribe un romance de 4 versos octosílabos sobre una muchacha que espera en la baranda."])
    encargo = pedir_encargo(cliente, POEMA, "poema")
    assert encargo.startswith("Escribe un romance")
    peticion = cliente.llamadas[0]
    assert peticion["model"] == "claude-sonnet-5-5"
    assert "4 versos" in peticion["messages"][0]["content"] and POEMA in peticion["messages"][0]["content"]


def test_rechaza_encargos_que_copian_el_texto():
    assert comparte_palabras("sobre verde que te quiero verde, verde viento y más", POEMA)
    assert not comparte_palabras("Escribe un romance sobre el viento verde", POEMA)
    cliente = ClienteFalso(["Escribe un romance que empiece «Verde que te quiero verde. Verde viento»."])
    with pytest.raises(ValueError, match="copia"):
        pedir_encargo(cliente, POEMA, "poema")


def test_generar_reanuda_sin_repetir_y_sobrevive_a_errores(tmp_path):
    cache = tmp_path / "encargos.jsonl"
    cache.write_text(json.dumps({"id": "a", "encargo": "Encargo A ya pagado"}) + "\n")
    unidades = [{"id": i, "texto": POEMA, "clase": "poema"} for i in ("a", "b", "c")]
    cliente = ClienteFalso(["Encargo B", RuntimeError("API caída")])
    resultado = generar(unidades, cache, cliente, hilos=1)
    assert resultado == {"a": "Encargo A ya pagado", "b": "Encargo B"}
    assert len(cliente.llamadas) == 2
    lineas = [json.loads(l) for l in cache.read_text().splitlines()]
    assert {"id": "c", "error": "API caída"} in lineas
    cliente2 = ClienteFalso(["Encargo C"])
    assert generar(unidades, cache, cliente2, hilos=1)["c"] == "Encargo C"
    assert len(cliente2.llamadas) == 1


def test_pedir_encargo_salta_los_bloques_de_razonamiento():
    pensamiento = SimpleNamespace(type="thinking", thinking="Cuento los versos…")
    texto = SimpleNamespace(type="text", text="Escribe un romance breve sobre la espera.")
    cliente = SimpleNamespace(messages=SimpleNamespace(create=lambda **kw: SimpleNamespace(content=[pensamiento, texto])))
    assert pedir_encargo(cliente, POEMA, "poema") == "Escribe un romance breve sobre la espera."


def test_respuesta_sin_texto_da_un_error_claro():
    solo_pensamiento = SimpleNamespace(content=[SimpleNamespace(type="thinking", thinking="…")])
    cliente = SimpleNamespace(messages=SimpleNamespace(create=lambda **kw: solo_pensamiento))
    with pytest.raises(ValueError, match="sin texto"):
        pedir_encargo(cliente, POEMA, "poema")


def test_respuesta_cortada_por_los_tokens_da_un_error():
    cortada = SimpleNamespace(stop_reason="max_tokens", content=[SimpleNamespace(type="text", text="Escribe una gacela de cu")])
    cliente = SimpleNamespace(messages=SimpleNamespace(create=lambda **kw: cortada))
    with pytest.raises(ValueError, match="cortada"):
        pedir_encargo(cliente, "Gacela del amor imprevisto", "poema")
