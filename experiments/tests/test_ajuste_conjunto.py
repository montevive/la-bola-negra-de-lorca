import pytest

from ajuste_fino.conjunto import SISTEMA_CONTINUAR, continuacion, enmascarar, escribir_jsonl, leer_jsonl, registros, unidades
from ajuste_fino.encargos import SISTEMA
from ajuste_fino.seleccion import Pieza

ROMANCERO = Pieza("obras-completas-i", "21-romancero-gitano.md", "Romancero gitano", "Poesía", "Libro de poemas",
                  "## Romance sonámbulo\n\nVerde que te quiero verde.\n\n## Preciosa y el aire\n\nSu luna de pergamino.\n", False)
BODAS = Pieza("teatro-completo", "14-bodas-de-sangre.md", "Bodas de sangre", "Teatro", "Obra teatral",
              "NOVIO. Madre.\n\nMADRE. ¿Qué?\n", False)
DUENDE = Pieza("obras-completas-i", "12-teoria-y-juego-del-duende.md", "Teoría y juego del duende", "Prosa", "Conferencia",
               "Señoras y señores.\n", False)
DIVAN = Pieza("obras-completas-i", "25-divan-del-tamarit.md", "Diván del Tamarit", "Poesía", "Libro de poemas",
              "## Gacela del amor imprevisto\n\nNadie comprendía el perfume.\n", True)


def test_unidades():
    u = unidades([ROMANCERO, BODAS, DUENDE, DIVAN])
    assert [(x["id"], x["clase"], x["reservada"]) for x in u] == [
        ("obras-completas-i/21-romancero-gitano#1", "poema", False),
        ("obras-completas-i/21-romancero-gitano#2", "poema", False),
        ("teatro-completo/14-bodas-de-sangre#1", "pasaje", False),
        ("obras-completas-i/25-divan-del-tamarit#1", "poema", True),
    ]


def test_registros_separan_las_reservadas():
    piezas = [ROMANCERO, BODAS, DUENDE, DIVAN]
    u = unidades(piezas)
    encargos = {x["id"]: f"Encargo de {x['id']}" for x in u}
    entrenamiento, evaluacion = registros(piezas, u, encargos)
    textos_ent = " ".join(r.get("texto", "") + r.get("respuesta", "") for r in entrenamiento)
    textos_eva = " ".join(r.get("texto", "") + r.get("respuesta", "") for r in evaluacion)
    assert "Nadie comprendía" not in textos_ent and "Nadie comprendía" in textos_eva
    assert {r["tipo"] for r in entrenamiento} == {"encargo"}
    continuaciones = [r for r in entrenamiento if r["sistema"] == SISTEMA_CONTINUAR]
    assert [r["encargo"] for r in continuaciones] == [
        "Continúa este texto tuyo:\n\n## Romance sonámbulo\n\nVerde que te quiero verde.",
        "Continúa este texto tuyo:\n\nNOVIO. Madre.",
    ]
    assert continuaciones[0]["respuesta"] == "## Preciosa y el aire\n\nSu luna de pergamino."
    encargo = next(r for r in entrenamiento if r["sistema"] == SISTEMA)
    assert encargo["respuesta"].startswith("Romance sonámbulo")


def test_registros_sin_encargo_solo_entra_la_continuacion():
    entrenamiento, _ = registros([ROMANCERO], unidades([ROMANCERO]), {})
    assert [r["sistema"] for r in entrenamiento] == [SISTEMA_CONTINUAR]


def test_continuacion_parte_por_lineas_o_descarta():
    assert continuacion("Verso uno\nverso dos\nverso tres\nverso cuatro") == ("Verso uno\nverso dos", "verso tres\nverso cuatro")
    assert continuacion("Un solo verso.") is None


def test_enmascarar():
    assert enmascarar([1, 2, 3], [4, 5]) == ([1, 2, 3, 4, 5], [-100, -100, -100, 4, 5])
    with pytest.raises(ValueError):
        enmascarar([1, 2], [])


def test_jsonl_ida_y_vuelta(tmp_path):
    filas = [{"tipo": "texto", "texto": "Verde ñ"}]
    escribir_jsonl(tmp_path / "x.jsonl", filas)
    assert leer_jsonl(tmp_path / "x.jsonl") == filas


def test_registros_continuan_solo_los_generos_pedidos():
    piezas = [ROMANCERO, BODAS]
    entrenamiento, _ = registros(piezas, unidades(piezas), {}, generos_continuar={"Poesía"})
    assert [r["encargo"] for r in entrenamiento] == ["Continúa este texto tuyo:\n\n## Romance sonámbulo\n\nVerde que te quiero verde."]


def test_registros_repiten_los_encargos_de_verso_medido_solo_en_entrenamiento():
    piezas = [ROMANCERO, DIVAN]
    u = unidades(piezas)
    encargos = {u[0]["id"]: "Escribe un romance de octosílabos con asonancia á-a.",
                u[1]["id"]: "Escribe un poema en versos libres sobre el aire.",
                u[2]["id"]: "Escribe una gacela de endecasílabos."}
    entrenamiento, evaluacion = registros(piezas, u, encargos, generos_continuar=set(), peso_medido=2)
    assert [r["encargo"] for r in entrenamiento] == [encargos[u[0]["id"]], encargos[u[0]["id"]], encargos[u[1]["id"]]]
    assert [r["encargo"] for r in evaluacion] == [encargos[u[2]["id"]]]


def test_es_medido():
    from ajuste_fino.conjunto import es_medido
    assert es_medido("Escribe un romance de 16 versos octosílabos, con asonancia á-a en los pares")
    assert es_medido("Escribe un soneto de endecasílabos")
    assert not es_medido("Escribe un poema en versos libres, de medida irregular, sin rima")
    assert not es_medido("Escribe la escena en que la Madre recibe al Novio")
