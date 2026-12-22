import pytest

from agente_lorca.contexto import ErrorMundo
from agente_lorca.manuscrito import ErrorManuscrito, Manuscrito, cambio

PLAN = {"titulo_trabajo": "La piedra oscura", "subtitulo": "Drama epéntico", "titulo_decidido": True,
        "argumento": "Carlos y el Casino.", "estructura": "Tres actos.", "personajes": "CARLOS, LA HERMANA, EL PADRE, DON PANCRACIO", "motivo": "Primer plan."}


@pytest.fixture
def manuscrito(datos, cfg, tmp_path) -> Manuscrito:
    m = Manuscrito(tmp_path / "ejecucion", cfg.limites, fragmento_intocable=True)
    m.sembrar(datos / "obras" / "teatro-completo" / "34-la-bola-negra.md")
    return m


def test_sembrar_carga_el_fragmento(manuscrito):
    assert [p.id for p in manuscrito.activas()] == ["personajes", "a1-gabinete"]
    assert "CARLOS (20 años)" in manuscrito.texto("personajes")
    assert manuscrito.texto("a1-gabinete").startswith("*Gabinete")


def test_escribir_y_versiones(manuscrito, ctx):
    r = manuscrito.escribir("a2-casino", 2, 1, 10, "El Casino", "SOCIO 1.º Bola negra.\n\nSOCIO 2.º Otra.", "primera", ctx)
    assert r["version"] == 1 and ctx.palabras_hoy == r["palabras"]
    ctx.dia = 2
    r2 = manuscrito.revisar("a2-casino", [{"buscar": "Otra.", "reemplazar": "Y otra más, negra."}], "retoque", ctx)
    assert r2["version"] == 2 and r2["cambio_pct"] > 0
    recargado = Manuscrito(manuscrito.carpeta, manuscrito.limites)
    assert recargado.pieza("a2-casino").version == 2


def test_una_reescritura_completa_por_dia(manuscrito, ctx):
    manuscrito.escribir("a2-casino", 2, 1, 10, "El Casino", "SOCIO 1.º Bola negra.", "", ctx)
    with pytest.raises(ErrorManuscrito, match="ya la has escrito entera hoy"):
        manuscrito.escribir("a2-casino", 2, 1, 10, "El Casino", "SOCIO 1.º Otra cosa.", "", ctx)


def test_cupo_y_escritorio(manuscrito, ctx):
    ctx.cupo = 3
    with pytest.raises(ErrorMundo, match="Se te ha ido el día"):
        manuscrito.escribir("a2-casino", 2, 1, 10, "El Casino", "SOCIO 1.º Bola negra otra vez.", "", ctx)
    ctx.cupo, ctx.escritorio = 1000, False
    with pytest.raises(ErrorMundo, match="mesa de trabajo"):
        manuscrito.escribir("a2-casino", 2, 1, 10, "El Casino", "SOCIO 1.º Bola.", "", ctx)


def test_formato(manuscrito, ctx):
    with pytest.raises(ErrorManuscrito, match="encabezados"):
        manuscrito.escribir("a2-casino", 2, 1, 10, "El Casino", "## Acto segundo\n\nSOCIO. Hola.", "", ctx)
    with pytest.raises(ErrorManuscrito, match="minúsculas"):
        manuscrito.escribir("Acto Dos", 2, 1, 10, "El Casino", "SOCIO. Hola.", "", ctx)
    r = manuscrito.escribir("a2-casino", 2, 1, 10, "El Casino", "BOTONES. Señorito.\n\nCARLOS. Ya voy.", "", ctx)
    assert any("BOTONES" in a for a in r["avisos"]) and not any("CARLOS" in a for a in r["avisos"])


def test_fragmento_intocable(manuscrito, ctx):
    original = manuscrito.texto("a1-gabinete")
    with pytest.raises(ErrorManuscrito, match="no tocarlas"):
        manuscrito.escribir("a1-gabinete", 1, 1, 10, "Gabinete", original.replace("No.", "Sí."), "", ctx)
    with pytest.raises(ErrorManuscrito, match="no tocarlas"):
        manuscrito.revisar("a1-gabinete", [{"buscar": "CARLOS. No.", "reemplazar": "CARLOS. Sí."}], "", ctx)
    r = manuscrito.escribir("a1-gabinete", 1, 1, 10, "Gabinete", original + "\nHERMANA. Pues sal.\n", "sigo", ctx)
    assert r["version"] == 2
    with pytest.raises(ErrorManuscrito, match="no se archivan"):
        manuscrito.organizar("a1-gabinete", "archivar", 1, 1, 10, "", ctx)


def test_revisar_es_todo_o_nada(manuscrito, ctx):
    manuscrito.escribir("a2-casino", 2, 1, 10, "El Casino", "SOCIO. Bola negra.\n\nSOCIO. Bola negra.", "", ctx)
    with pytest.raises(ErrorManuscrito, match="aparece 2 veces"):
        manuscrito.revisar("a2-casino", [{"buscar": "SOCIO. Bola negra.", "reemplazar": "X"}], "", ctx)
    with pytest.raises(ErrorManuscrito, match="no aparece"):
        manuscrito.revisar("a2-casino", [{"buscar": "\n\nSOCIO", "reemplazar": "\n\nUN SOCIO"}, {"buscar": "inexistente", "reemplazar": "y"}], "", ctx)
    assert manuscrito.pieza("a2-casino").version == 1


def test_cambio():
    assert cambio("uno dos tres", "uno dos tres") == 0
    assert 0 < cambio("uno dos tres cuatro", "uno dos tres cinco") < 1


def test_plan_y_compilar(manuscrito, ctx):
    manuscrito.actualizar_plan(PLAN, 1)
    assert "La piedra oscura" in manuscrito.plan_texto() and "decidido" in manuscrito.plan_texto()
    manuscrito.escribir("a2-casino", 2, 1, 10, "El Casino", "SOCIO 1.º Bola negra.", "", ctx)
    manuscrito.escribir("a2-calle", 2, 2, 10, "La calle", "PASEANTE. Ya lo saben todos.", "", ctx)
    obra = manuscrito.compilar({"titulo": "La piedra oscura", "subtitulo": "Drama epéntico"})
    assert obra.index("## Personajes") < obra.index("## Acto primero") < obra.index("## Acto segundo")
    assert "#### Cuadro primero" in obra and "#### Cuadro segundo" in obra
    assert obra.count("#### Cuadro") == 2


def test_personajes_admiten_inserciones_pero_no_cambios(manuscrito, ctx):
    r = manuscrito.revisar("personajes", [{"buscar": "LA HERMANA", "reemplazar": "LA HERMANA\n\nDON PANCRACIO, abogado"}], "", ctx)
    assert r["version"] == 2
    with pytest.raises(ErrorManuscrito, match="personajes que ya tenías"):
        manuscrito.revisar("personajes", [{"buscar": "LA HERMANA\n\n", "reemplazar": ""}], "", ctx)
