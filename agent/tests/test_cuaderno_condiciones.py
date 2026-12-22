import pytest

from agente_lorca import condiciones
from agente_lorca.cuaderno import Cuaderno, ErrorCuaderno
from agente_lorca.manuscrito import Manuscrito
from tests.test_manuscrito import PLAN


@pytest.fixture
def cuaderno(tmp_path) -> Cuaderno:
    return Cuaderno(tmp_path, max_palabras=20)


def test_vocabulario_y_longitud(cuaderno, ctx):
    with pytest.raises(ErrorCuaderno, match="no es una palabra de tu cuaderno"):
        cuaderno.anotar("idea", "Uso la herramienta de escribir.", "", [], ctx)
    with pytest.raises(ErrorCuaderno, match="breves"):
        cuaderno.anotar("idea", "palabra " * 25, "", [], ctx)
    for meta in ("El evaluador pide ocho mil.", "Pero el sistema no la deja cerrar."):
        with pytest.raises(ErrorCuaderno, match="no es una palabra de tu cuaderno"):
            cuaderno.anotar("duda", meta, "", [], ctx)
    assert cuaderno.anotar("idea", "En el Casino nadie dice por qué.", "", [], ctx)["n"] == 1


def test_pendientes(cuaderno, ctx):
    p = cuaderno.anotar("pendiente", "Falta la escena del padre.", "a1-gabinete", [], ctx)
    assert [e["n"] for e in cuaderno.pendientes()] == [p["n"]]
    with pytest.raises(ErrorCuaderno, match="ningún pendiente abierto"):
        cuaderno.anotar("decision", "Hecho.", "", [99], ctx)
    cuaderno.anotar("decision", "Escrita la escena del padre.", "", [p["n"]], ctx)
    assert cuaderno.pendientes() == []


def test_renderizar_con_fecha_en_espanol(cuaderno, ctx):
    cuaderno.anotar("idea", "Nota.", "", [], ctx)
    cuaderno.renderizar()
    assert "### Huerta de San Vicente, martes 14 de julio de 1936" in cuaderno.md.read_text()


def test_condiciones(datos, cfg, tmp_path, ctx):
    carpeta = tmp_path / "ejecucion"
    m = Manuscrito(carpeta, cfg.limites)
    m.sembrar(datos / "obras" / "teatro-completo" / "34-la-bola-negra.md")
    c = Cuaderno(carpeta, 150)
    cfg.condiciones |= {"dias_minimos": 2, "proporcion_palabras": 0.0}
    inicial = condiciones.evaluar(m, c, cfg, 1, 1000)
    assert not inicial["todas"]
    m.actualizar_plan(PLAN, 1)
    m.revisar("personajes", [{"buscar": "LA HERMANA", "reemplazar": "LA HERMANA\n\nDON PANCRACIO, abogado\n\nDON SEXIFONTE, banquero"}], "", ctx)
    m.revisar("a1-gabinete", [{"buscar": "CARLOS. No.", "reemplazar": "CARLOS. No.\n\nHERMANA. Pues yo sí salgo al campo."}], "", ctx)
    m.registrar_lectura(1, ["*"], ["padre"])
    assert condiciones.evaluar(m, c, cfg, 1, 1000)["todas"] is False
    final = condiciones.evaluar(m, c, cfg, 2, 1000)
    assert final["todas"], condiciones.texto(final)
    ctx.dia = 2
    m.revisar("a1-gabinete", [{"buscar": "Pues yo sí salgo al campo.", "reemplazar": "Pues yo sí salgo al campo, que hoy se muere la tarde de calor y de luz amarilla."}], "", ctx)
    tras_cambio = condiciones.evaluar(m, c, cfg, 2, 1000)
    lectura = next(x for x in tras_cambio["condiciones"] if x["nombre"] == "lectura completa en voz alta")
    assert not lectura["cumple"]


def test_revision_acumulada_y_cuartillas_exentas(datos, cfg, tmp_path, ctx):
    carpeta = tmp_path / "ejecucion"
    m = Manuscrito(carpeta, cfg.limites)
    m.sembrar(datos / "obras" / "teatro-completo" / "34-la-bola-negra.md")
    texto = "\n\n".join(f"SOCIO {i}. Bola negra, y nadie dice por qué en esta casa." for i in range(1, 9))
    m.escribir("a2-casino", 2, 1, 10, "El Casino", texto, "", ctx)
    sin_revisar = lambda: next(x for x in condiciones.evaluar(m, Cuaderno(carpeta, 150), cfg, 30, 1)["condiciones"] if "revisadas" in x["nombre"])
    assert not sin_revisar()["cumple"] and sin_revisar()["detalle"] == "a2-casino"
    ctx.dia = 2
    m.revisar("a2-casino", [{"buscar": "SOCIO 1. Bola negra, y nadie", "reemplazar": "SOCIO 1. Bola negra, nadie"}], "", ctx)
    assert not sin_revisar()["cumple"]
    m.revisar("a2-casino", [{"buscar": "SOCIO 2. Bola negra, y nadie dice por qué en esta casa.", "reemplazar": "SOCIO 2. Calla."}], "", ctx)
    assert sin_revisar()["cumple"]


def test_la_extension_solo_se_exige_si_se_pide(datos, cfg, tmp_path):
    m = Manuscrito(tmp_path / "ejecucion", cfg.limites)
    m.sembrar(datos / "obras" / "teatro-completo" / "34-la-bola-negra.md")
    nombres = lambda: [x["nombre"] for x in condiciones.evaluar(m, Cuaderno(tmp_path / "ejecucion", 150), cfg, 30, 12000)["condiciones"]]
    assert "extensión suficiente" not in nombres()
    cfg.condiciones["exigir_extension"] = True
    assert "extensión suficiente" in nombres()
