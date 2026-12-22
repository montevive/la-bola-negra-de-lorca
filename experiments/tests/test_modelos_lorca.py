import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pruebas" / "modelos"))
from modelos_lorca import Biblioteca, con_modelos  # noqa: E402

POEMAS = [
    {"id": "a#1", "texto": "Romance sonámbulo\n\nVerde que te quiero verde.\nVerde viento. Verdes ramas.", "reservada": False},
    {"id": "a#2", "texto": "Canción de jinete\n\nCórdoba.\nLejana y sola.", "reservada": False},
    {"id": "b#1", "texto": "Gacela del amor imprevisto\n\nNadie comprendía el perfume.", "reservada": True},
    {"id": "a#3", "texto": "Romance largo\n\n" + "\n".join(["verso del romance"] * 60), "reservada": False},
]


def test_elige_los_poemas_mas_parecidos_al_encargo():
    b = Biblioteca(POEMAS)
    assert [p["id"] for p in b.elegir("Escribe un romance verde con viento", 1)] == ["a#1"]


def test_no_usa_las_obras_reservadas_ni_los_poemas_largos():
    b = Biblioteca(POEMAS, max_versos=40)
    ids = [p["id"] for p in b.elegir("Escribe una gacela del amor imprevisto o un romance largo", 3)]
    assert "b#1" not in ids and "a#3" not in ids


def test_con_modelos_pone_los_poemas_antes_del_encargo():
    texto = con_modelos("Escribe un romance.", [POEMAS[0]])
    assert texto.index("Verde que te quiero verde") < texto.index("Escribe un romance.")
    assert texto.endswith("Escribe un romance.")


def test_la_forma_pedida_manda_sobre_el_parecido_del_contenido():
    poemas = [{"id": "x#1", "texto": "Encrucijada\n\nEl agua de la Vega a mediodía, el aguador y el camino.", "reservada": False},
              {"id": "x#2", "texto": "Romance de la pena negra\n\nLas piquetas de los gallos.", "reservada": False}]
    elegidos = Biblioteca(poemas).elegir("Escribe un romance sobre el aguador que sube por el camino de la Vega a mediodía", 1)
    assert [p["id"] for p in elegidos] == ["x#2"]
