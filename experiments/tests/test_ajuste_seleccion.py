from pathlib import Path

from ajuste_fino.limpieza import limpiar
from ajuste_fino.seleccion import seleccionar


def obra(carpeta: Path, archivo: str, titulo: str, genero: str, tipo: str, cuerpo: str = "Texto de la obra.") -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / archivo).write_text(f'---\ntitulo: "{titulo}"\ntipo: "{tipo}"\ngenero: "{genero}"\n---\n\n# {titulo}\n\n{cuerpo}\n')


def test_limpiar_quita_marcas_de_edicion():
    texto = ("# Romance\n\nVerde que te quiero verde.\\\nVerde viento.[^3] Verdes ramas.\\\n\n"
             "<!-- trozo: x.xhtml -->\nVer [la nota](#n3) y [otra][4].\n\n[^3]: Nota del editor.\n")
    limpio = limpiar(texto)
    assert "\\" not in limpio and "[^" not in limpio and "Nota del editor" not in limpio and "<!--" not in limpio
    assert "Verde que te quiero verde.\nVerde viento. Verdes ramas." in limpio
    assert "Ver la nota y otra." in limpio
    assert "\n\n\n" not in limpio


def test_seleccionar(tmp_path):
    oc1, oc2, tc, gib = (tmp_path / d for d in ("obras-completas-i", "obras-completas-ii", "teatro-completo", "gibson-federico-garcia-lorca"))
    obra(oc1, "21-romancero-gitano.md", "Romancero gitano", "Poesía", "Libro de poemas")
    obra(oc1, "24-seis-poemas-gallegos.md", "Seis poemas gallegos", "Poesía", "Libro de poemas (en gallego)")
    obra(oc1, "27-cantares-populares.md", "Cantares populares", "Poesía", "Canciones populares (recopilación)")
    obra(oc1, "25-divan-del-tamarit.md", "Diván del Tamarit", "Poesía", "Libro de poemas")
    obra(oc1, "07-santa-lucia-y-san-lazaro.md", "Santa Lucía y San Lázaro", "Prosa", "Narración breve")
    obra(oc1, "12-teoria-y-juego-del-duende.md", "Teoría y juego del duende", "Prosa", "Conferencia")
    obra(oc1, "28-el-maleficio-de-la-mariposa.md", "El maleficio de la mariposa", "Teatro", "Obra teatral")
    obra(oc1, "29-los-titeres-de-cachiporra.md", "Los títeres de Cachiporra", "Teatro", "Obra teatral")
    obra(oc2, "10-bodas-de-sangre.md", "Bodas de sangre", "Teatro", "Obra teatral")
    obra(oc2, "12-dona-rosita-la-soltera.md", "Doña Rosita la soltera, o el lenguaje de las flores", "Teatro", "Obra teatral")
    obra(oc2, "14-viaje-a-la-luna.md", "Viaje a la luna", "Cine", "Guion cinematográfico")
    obra(oc2, "15-impresiones-y-paisajes.md", "Impresiones y paisajes", "Prosa", "Libro de viajes")
    obra(tc, "01-los-titeres-de-cachiporra.md", "Los títeres de Cachiporra", "Teatro", "Obra teatral")
    obra(tc, "10-viaje-a-la-luna.md", "Viaje a la luna", "Cine", "Guion cinematográfico")
    obra(tc, "14-bodas-de-sangre.md", "Bodas de sangre", "Teatro", "Obra teatral")
    obra(tc, "16-dona-rosita-la-soltera.md", "Doña Rosita la soltera o El lenguaje de las flores", "Teatro", "Obra teatral")
    obra(tc, "23-la-zapatera-otra-version.md", "La zapatera prodigiosa (otra versión)", "Teatro", "Otra versión")
    obra(tc, "34-la-bola-negra.md", "La bola negra", "Teatro", "Teatro inconcluso")
    obra(tc, "38-lista-de-titulos.md", "Lista de títulos de obras en preparación", "Documento", "Lista de proyectos")
    obra(tc, "39-musica-de-teatro.md", "Música de teatro", "Música", "Canciones de teatro (partituras)")
    obra(gib, "01-federico-garcia-lorca.md", "Federico García Lorca", "Biografía", "Biografía")

    piezas = seleccionar(tmp_path)
    entran = {p.id for p in piezas if not p.reservada}
    reservadas = {p.id for p in piezas if p.reservada}
    assert entran == {
        "obras-completas-i/21-romancero-gitano", "obras-completas-i/12-teoria-y-juego-del-duende",
        "obras-completas-i/28-el-maleficio-de-la-mariposa", "obras-completas-ii/15-impresiones-y-paisajes",
        "teatro-completo/01-los-titeres-de-cachiporra", "teatro-completo/10-viaje-a-la-luna",
        "teatro-completo/14-bodas-de-sangre", "teatro-completo/34-la-bola-negra",
    }
    assert reservadas == {
        "obras-completas-i/25-divan-del-tamarit", "obras-completas-i/07-santa-lucia-y-san-lazaro",
        "teatro-completo/16-dona-rosita-la-soltera",
    }
    assert all(p.texto and not p.texto.startswith("---") for p in piezas)


def test_ninguna_reservada_entra_en_otra_edicion(tmp_path):
    obra(tmp_path / "obras-completas-ii", "12-dona-rosita.md", "Doña Rosita la soltera, o el lenguaje de las flores", "Teatro", "Obra teatral")
    obra(tmp_path / "teatro-completo", "16-dona-rosita.md", "Doña Rosita la soltera o El lenguaje de las flores", "Teatro", "Obra teatral")
    assert all(p.reservada for p in seleccionar(tmp_path))


def test_limpiar_llamadas_numericas_tablas_y_escapes():
    texto = ("dice que el tiempo de los besos no ha llegado[1]\n\n\\*\n\n"
             "|                   |                |\n|-------------------|----------------|\n"
             "| YERMA             | HEMBRA         |\n| MARÍA             | CUÑADA PRIMERA |\n")
    assert limpiar(texto) == "dice que el tiempo de los besos no ha llegado\n\n*\n\nYERMA\nHEMBRA\nMARÍA\nCUÑADA PRIMERA\n"


def test_limpiar_quita_los_adornos_entre_poemas():
    texto = ("gira, corazón.\n\n…oooOOOooo…\n\n## Canción otoñal\n\nNada\n\n…oooOOO OOOooo…\n\n"
             "… oooOOO OOOooo…\nya\n...oooOOOooo...\nLa\n…oooOOOOOOooo…\n")
    assert limpiar(texto) == "gira, corazón.\n\n## Canción otoñal\n\nNada\n\nya\nLa\n"


def test_limpiar_quita_el_adorno_con_restos_al_final_de_la_linea():
    assert limpiar("la luna\\\n...oooOOOooo...\\\nel aire\n…oooOOO OOOooo…  \n") == "la luna\nel aire\n"
