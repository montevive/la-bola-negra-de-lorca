import pytest

from reparto import cargar

YAML = """
Padre: {voz: {tipo: element, id: abc}, color: "#5a4632", estatura: 1.78, figura: corpulento}
Hermana: {falda: sí, estatura: 1.6}
José Manuel: {}
Lorenzo: {alias: ["VOZ DE LORENZO"]}
Esquiadores: {coro: [Esquiador primero, Esquiador segundo], alias: ["LOS ESQUIADORES"]}
Esquiador primero: {}
Esquiador segundo: {}
"""


def escribir(tmp_path, texto):
    ruta = tmp_path / "reparto.yaml"
    ruta.write_text(texto, encoding="utf-8")
    return ruta


def test_busca_sin_mayusculas_y_por_alias(tmp_path):
    r = cargar(escribir(tmp_path, YAML))
    assert r.buscar("PADRE").figura == "corpulento"
    assert r.buscar("JOSÉ  MANUEL").nombre == "José Manuel"
    assert r.buscar("VOZ DE LORENZO").nombre == "Lorenzo"
    assert [p.nombre for p in r.cuerpos(r.buscar("LOS ESQUIADORES"))] == ["Esquiador primero", "Esquiador segundo"]
    assert r.buscar("Hermana").falda is True and r.buscar("Padre").falda is False
    assert r.buscar("nadie") is None


def test_nombre_acabado_en_numero(tmp_path):
    with pytest.raises(ValueError, match="número"):
        cargar(escribir(tmp_path, "Socio 1: {}\n"))


def test_coro_con_miembro_desconocido(tmp_path):
    with pytest.raises(ValueError, match="Fantasma"):
        cargar(escribir(tmp_path, "Coro: {coro: [Fantasma]}\n"))


def test_voz_de_tipo_desconocido(tmp_path):
    cargar(escribir(tmp_path, "Hermana: {voz: {tipo: referencia, id: m1}}\n"))
    with pytest.raises(ValueError, match="clonada"):
        cargar(escribir(tmp_path, "Hermana: {voz: {tipo: clonada, id: m1}}\n"))


def test_modelo_opcional(tmp_path):
    r = cargar(escribir(tmp_path, "Hermana: {modelo: personas/hermana.blend}\nPadre: {}\n"))
    assert r.buscar("Hermana").modelo == "personas/hermana.blend"
    assert r.buscar("Padre").modelo is None


def test_modelo_que_no_es_blend(tmp_path):
    with pytest.raises(ValueError, match="modelo"):
        cargar(escribir(tmp_path, "Hermana: {modelo: personas/hermana.png}\n"))
