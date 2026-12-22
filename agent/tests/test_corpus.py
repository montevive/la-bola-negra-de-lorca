import pytest

from agente_lorca.corpus import Corpus, ErrorCorpus


@pytest.fixture
def corpus(datos) -> Corpus:
    return Corpus(datos / "obras" / "teatro-completo")


def test_catalogo_y_mediana(corpus):
    catalogo = corpus.catalogo()
    assert "`14-bodas-de-sangre`" in catalogo and "*Bodas de sangre*" in catalogo
    assert corpus.mediana_dramas() > 0


@pytest.mark.parametrize("ref", ["14-bodas-de-sangre", "14", "Bodas de sangre", "bodas"])
def test_resolver(corpus, ref):
    assert corpus.resolver(ref).id == "14-bodas-de-sangre"


def test_resolver_sugiere_si_no_encuentra(corpus):
    with pytest.raises(ErrorCorpus, match="Quizá"):
        corpus.resolver("Bodas de sengre al revés")


def test_leer_indice_seccion_y_partes(corpus):
    indice = corpus.leer("bodas", "", 1, 20)
    assert "Acto primero" in indice["indice"] and "CUADRO PRIMERO" in indice["indice"]
    parte1 = corpus.leer("bodas", "Acto primero", 1, 20)
    assert parte1["de"] > 1 and parte1["hay_mas"]
    ultima = corpus.leer("bodas", "Acto primero", parte1["de"], 20)
    assert not ultima["hay_mas"]
    with pytest.raises(ErrorCorpus):
        corpus.leer("bodas", "Acto primero", parte1["de"] + 1, 20)
    with pytest.raises(ErrorCorpus, match="Secciones"):
        corpus.leer("bodas", "Acto quinto", 1, 20)


def test_buscar(corpus):
    palabras = corpus.buscar("navaja", "palabras", [], 20)
    assert palabras["total"] == 2
    assert palabras["resultados"][0]["seccion"] == "CUADRO PRIMERO"
    regex = corpus.buscar(r"sangre\b", "regex", ["bodas"], 1)
    assert regex["total"] >= 2 and regex["mostrados"] == 1
    with pytest.raises(ErrorCorpus):
        corpus.buscar("(", "regex", [], 20)
