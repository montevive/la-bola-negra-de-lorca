from ajuste_fino.ciega import hoja_ciega

TEXTOS = {"base": "Gacela primera", "lora": "Gacela segunda", "opus": "Gacela tercera"}
RESULTADOS = {m: [{"id": "x#1", "encargo": "Escribe una gacela.", "texto": t}] for m, t in TEXTOS.items()}


def test_hoja_ciega_anonima_y_reproducible():
    hoja, clave = hoja_ciega(RESULTADOS, semilla=7)
    assert "base" not in hoja and "lora" not in hoja and "opus" not in hoja
    assert "Escribe una gacela." in hoja and all(f"### {l}" in hoja for l in "ABC")
    assert sorted(clave["x#1"].values()) == ["base", "lora", "opus"]
    for letra, modelo in clave["x#1"].items():
        assert hoja.index(f"### {letra}") < hoja.index(TEXTOS[modelo])
    assert hoja_ciega(RESULTADOS, semilla=7) == (hoja, clave)


def test_hoja_ciega_quita_el_adorno_que_delataria_a_la_lora():
    resultados = {"base": [{"id": "x#1", "encargo": "Escribe.", "texto": "Higuera\n\nla noche"}],
                  "lora": [{"id": "x#1", "encargo": "Escribe.", "texto": "Higuera\n\nlos grillos\n\n…oooOOOooo…"}]}
    hoja, _ = hoja_ciega(resultados, semilla=7)
    assert "ooo" not in hoja and "los grillos\n" in hoja


def test_hoja_ciega_quita_el_enfasis_markdown_que_delataria_a_los_otros():
    resultados = {"base": [{"id": "x#1", "encargo": "Escribe.", "texto": "# **GACELA DEL ECLIPSE**\n\n*¡Ay, agua fría!*\nla noche"}],
                  "lora": [{"id": "x#1", "encargo": "Escribe.", "texto": "Gacela\n\nlos grillos"}]}
    hoja, _ = hoja_ciega(resultados, semilla=7)
    assert "*" not in hoja and "# GACELA" not in hoja and "GACELA DEL ECLIPSE\n\n¡Ay, agua fría!\nla noche" in hoja
