from ajuste_fino.copias import Indice, copiados

CORPUS = ["Verde que te quiero verde.\nVerde viento. Verdes ramas.\nEl barco sobre la mar\ny el caballo en la montaña."]


def test_detecta_secuencia_larga_y_la_funde_en_un_tramo():
    texto = "Hoy digo: verde viento verdes ramas el barco sobre la mar y nada más."
    r = copiados(texto, Indice(CORPUS))
    assert r["secuencias"] == ["verde viento verdes ramas el barco sobre la mar y"]


def test_detecta_verso_entero_aunque_cambie_la_puntuacion():
    assert copiados("Canción\n\n¡El barco sobre la mar!\nY otra cosa", Indice(CORPUS))["versos"] == ["El barco sobre la mar"]


def test_no_marca_coincidencias_cortas():
    r = copiados("Verde que te quiero, dijo la niña al barco.", Indice(CORPUS))
    assert r == {"secuencias": [], "versos": []}
