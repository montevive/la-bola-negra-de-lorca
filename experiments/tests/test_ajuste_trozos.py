from agente_lorca.corpus import contar_palabras
from ajuste_fino.trozos import poemas, ventanas


def test_ventanas_respetan_el_maximo_y_no_pierden_palabras():
    largo = " ".join(f"palabra{i}." for i in range(250))
    texto = "Primer párrafo corto.\n\n" + largo + "\n\nVerso uno\nverso dos\nverso tres\n\nFinal."
    trozos = ventanas(texto, 100)
    assert all(0 < contar_palabras(t) <= 100 for t in trozos)
    assert sum(contar_palabras(t) for t in trozos) == contar_palabras(texto)


def test_ventanas_juntan_parrafos_hasta_el_maximo():
    texto = "\n\n".join(["uno dos tres"] * 10)
    assert ventanas(texto, 9) == ["uno dos tres\n\nuno dos tres\n\nuno dos tres"] * 3 + ["uno dos tres"]


def test_poemas_uno_por_encabezado_sin_secciones_vacias():
    texto = ("# Canciones\n\n## Teorías\n\n### Canción de las siete doncellas\n\nCantan las siete\ndoncellas.\n\n"
             "### Nocturno esquemático\n\nHinojo, serpiente y junco.\n")
    assert poemas(texto) == [
        "Canción de las siete doncellas\n\nCantan las siete\ndoncellas.",
        "Nocturno esquemático\n\nHinojo, serpiente y junco.",
    ]


def test_poemas_sin_encabezados_es_un_solo_poema():
    assert poemas("Verde que te quiero verde.\nVerde viento.\n") == ["Verde que te quiero verde.\nVerde viento."]


def test_poemas_descarta_secciones_con_dedicatoria():
    texto = ("## Canciones de luna\n\nA José F. Montesinos\n\n### La luna asoma\n\nCuando sale la luna\nse pierden las campanas.\n\n"
             "## Eros con bastón\n\n(1925)\n\n### Susto en el comedor\n\n¡Eras rosa!\n")
    assert poemas(texto) == [
        "La luna asoma\n\nCuando sale la luna\nse pierden las campanas.",
        "Susto en el comedor\n\n¡Eras rosa!",
    ]
