from agente_lorca import herramientas
from agente_lorca.proveedor import para_eco


def test_esquemas_cerrados():
    for d in herramientas.definiciones_api():
        esquema = d["input_schema"]
        assert d["eager_input_streaming"] and "strict" not in d
        assert esquema["additionalProperties"] is False
        assert sorted(esquema["required"]) == sorted(esquema["properties"])
        for prop in esquema["properties"].values():
            if prop.get("type") == "array" and prop["items"].get("type") == "object":
                assert prop["items"]["additionalProperties"] is False


def test_validacion_y_nombres():
    assert herramientas.resolver_nombre("Anotar_En_Cuaderno") == "anotar_en_cuaderno"
    assert herramientas.resolver_nombre("inventada") is None
    assert herramientas.validar("anotar_en_cuaderno", {"tipo": "idea", "texto": "x", "pieza": "", "resuelve": []}) == []
    errores = herramientas.validar("anotar_en_cuaderno", {"tipo": "idea", "texto": "x"})
    assert errores and "required" in errores[0]
    assert herramientas.validar("terminar_jornada", "no es un objeto")


def test_eco_tras_fallback():
    contenido = [
        {"type": "thinking", "thinking": "a"},
        {"type": "tool_use", "id": "1", "name": "anotar_en_cuaderno", "input": {}},
        {"type": "text", "text": "antes"},
        {"type": "fallback", "from": {"model": "x"}, "to": {"model": "y"}},
        {"type": "text", "text": "después"},
        {"type": "tool_use", "id": "2", "name": "terminar_jornada", "input": {}},
    ]
    eco = para_eco(contenido)
    assert [b.get("id") or b.get("text") for b in eco] == ["antes", "después", "2"]
    assert para_eco(contenido[:3]) == contenido[:3]
