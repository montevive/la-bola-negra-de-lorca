from types import SimpleNamespace

from ajuste_fino.comparar import generar_anthropic


def test_generar_anthropic_salta_los_bloques_de_razonamiento():
    contenido = [SimpleNamespace(type="thinking", thinking="…"), SimpleNamespace(type="text", text="Gacela del agua")]
    cliente = SimpleNamespace(messages=SimpleNamespace(create=lambda **kw: SimpleNamespace(content=contenido)))
    assert generar_anthropic(cliente, "claude-opus-5-5", "SISTEMA", "Escribe una gacela.") == "Gacela del agua"


def test_encargos_reservados_deja_fuera_las_continuaciones():
    from ajuste_fino.comparar import encargos_reservados
    from ajuste_fino.conjunto import SISTEMA_CONTINUAR
    from ajuste_fino.encargos import SISTEMA
    registros = [{"tipo": "encargo", "sistema": SISTEMA_CONTINUAR, "encargo": "Continúa…", "respuesta": "a"},
                 {"tipo": "encargo", "sistema": SISTEMA, "encargo": "Escribe una gacela.", "respuesta": "b"},
                 {"tipo": "encargo", "sistema": SISTEMA, "encargo": "Escribe una casida.", "respuesta": "c"}]
    assert [r["encargo"] for r in encargos_reservados(registros, 1)] == ["Escribe una gacela."]


def test_generar_anthropic_deja_sitio_al_razonamiento():
    pedido = {}
    contenido = [SimpleNamespace(type="text", text="Gacela del agua")]
    cliente = SimpleNamespace(messages=SimpleNamespace(create=lambda **kw: pedido.update(kw) or SimpleNamespace(content=contenido)))
    generar_anthropic(cliente, "claude-opus-5-5", "SISTEMA", "Escribe una gacela.")
    assert pedido["max_tokens"] >= 8000   # 1500 for the text, like the LoRA, and the rest for thinking


def test_generar_llama_envia_el_nombre_del_modelo(monkeypatch):
    import io
    import json

    from ajuste_fino import comparar
    pedidos = []

    def abrir(peticion, timeout):
        pedidos.append(json.loads(peticion.data))
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": "Gacela"}}]}).encode())

    monkeypatch.setattr(comparar.urllib.request, "urlopen", abrir)
    assert comparar.generar_llama("http://x", "SISTEMA", "Escribe.", semilla=1, modelo="base") == "Gacela"
    assert pedidos[0]["model"] == "base"


def test_generar_anthropic_reintenta_si_la_respuesta_sale_cortada():
    respuestas = iter([SimpleNamespace(stop_reason="max_tokens", content=[SimpleNamespace(type="thinking", thinking="…")]),
                       SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text", text="Gacela del agua")])])
    cliente = SimpleNamespace(messages=SimpleNamespace(create=lambda **kw: next(respuestas)))
    assert generar_anthropic(cliente, "claude-sonnet-5-5", "SISTEMA", "Escribe una gacela.") == "Gacela del agua"
