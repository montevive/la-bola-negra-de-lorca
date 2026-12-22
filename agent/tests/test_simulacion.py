import json

import pytest

from agente_lorca.ejecucion import Ejecucion
from agente_lorca.jornada import RECORDATORIO
from agente_lorca.manuscrito import Manuscrito
from agente_lorca.proveedor import ClienteGuion
from tests.conftest import FRAGMENTO, escribir_guion, respuesta, uso
from tests.test_manuscrito import PLAN

ACTO_1 = FRAGMENTO.split("## Acto primero\n", 1)[1].strip()


def eventos(ejecucion: Ejecucion, tipo: str) -> list[dict]:
    return [e for e in ejecucion.bitacora.eventos() if e["tipo"] == tipo]


def resultados_de(ejecucion: Ejecucion, nombre: str) -> list[dict]:
    return [e["datos"] for e in eventos(ejecucion, "resultado") if e["datos"]["nombre"].lower() == nombre]


def test_cinco_dias_con_casos_raros(cfg, tmp_path):
    guion = escribir_guion(tmp_path / "guion", {
        1: [
            respuesta({"type": "thinking", "thinking": "Releo Bodas antes de nada."}, uso("leer_obra", {"obra": "bodas", "seccion": "", "parte": 1})),
            respuesta(uso("actualizar_plan", {**PLAN, "titulo_decidido": False})),
            respuesta(uso("escribir_pieza", {"id": "a1-gabinete", "acto": 1, "cuadro": 1, "orden": 10, "titulo": "Gabinete", "texto": ACTO_1 + "\n\nHERMANA. Pues sal.", "nota": "sigo"})),
            respuesta(uso("escribir_pieza", {"id": "a2-casino", "acto": 2, "cuadro": 1, "orden": 10, "titulo": "El Casino", "texto": "SOCIO 1.º Bola negra.\n\nSOCIO 2.º Bola negra.", "nota": ""})),
            respuesta({"type": "text", "text": "Me quedo mirando por la ventana."}, stop_reason="end_turn"),
            respuesta(uso("Anotar_En_Cuaderno", {"tipo": "pendiente", "texto": "Falta la escena del padre.", "pieza": "a1-gabinete", "resuelve": []})),
            respuesta(uso("leer_en_voz_alta", {"oyentes": ["padre"], "piezas": ["*"], "palabras_previas": "Os leo un poco."})),
            respuesta(uso("terminar_jornada", {"resumen": "Primer día: he seguido el gabinete.", "animo": "contento", "plan_manana": "El Casino."})),
        ],
        2: [
            {"error": "ValueError"},
            {**respuesta(uso("anotar_en_cuaderno", {"tipo": "idea", "texto": "El Casino como un tribunal.", "pieza": "", "resuelve": []})), "max_tokens_minimo": 64000},
            {"contenido": [], "stop_reason": "refusal", "stop_details": {"type": "refusal", "category": "general_harms"}},
            respuesta(uso("ver_manuscrito", {"piezas": []})),
            respuesta(
                {"type": "thinking", "thinking": "x"},
                uso("anotar_en_cuaderno", {"tipo": "idea", "texto": "ANTES DEL FALLBACK", "pieza": "", "resuelve": []}),
                {"type": "fallback", "from": {"model": "claude-sonnet-5-5"}, "to": {"model": "claude-sonnet-5"}},
                {"type": "text", "text": "Sigo."},
                uso("terminar_jornada", {"resumen": "Día raro.", "animo": "inquieto", "plan_manana": ""}),
            ),
        ],
        3: [
            respuesta(uso("escribir_pieza", {"id": "a3-calle", "acto": 3, "cuadro": 1, "orden": 10, "titulo": "La calle", "texto": "PASEANTE. Ya lo sabe todo el mundo.", "nota": ""})),
            respuesta(uso("anotar_en_cuaderno", {"tipo": "idea", "texto": "En el Casino nadie dice por qué.", "pieza": "", "resuelve": []})),
        ],
        4: [
            respuesta(uso("revisar_pieza", {"id": "a2-casino", "cambios": [{"buscar": "SOCIO 2.º Bola negra.", "reemplazar": "SOCIO 2.º Bola negra, y nadie dice por qué."}], "nota": "más seco"})),
            respuesta(uso("evaluar_estado", {})),
            respuesta(uso("dar_por_terminada", {"decision": "terminada", "titulo": "La bola negra", "subtitulo": "", "justificacion": "Ya está."})),
        ],
    })
    proveedor = ClienteGuion(guion)
    ejecucion = Ejecucion.nueva(cfg, proveedor, "prueba")
    assert ejecucion.correr(5) == "pausa"

    assert ejecucion.estado["dia"] == 5 and ejecucion.estado["fin"] is None and ejecucion.estado["dia_abierto"] is None
    m = Manuscrito(ejecucion.carpeta, cfg.limites)
    assert m.pieza("a1-gabinete").version == 2 and m.pieza("a2-casino").version == 2
    assert "a3-calle" not in m.piezas

    textos = [e["texto"] for e in ejecucion.taller.cuaderno.entradas()]
    assert "ANTES DEL FALLBACK" not in textos
    assert sum(1 for e in ejecucion.taller.cuaderno.entradas() if e["tipo"] == "diario") == 5
    assert [e["texto"] for e in ejecucion.taller.cuaderno.pendientes()] == ["Falta la escena del padre."]

    reintentos = [e["datos"]["motivo"] for e in eventos(ejecucion, "reintento")]
    assert reintentos.count("json_invalido") == 1 and reintentos.count("max_tokens") == 1
    assert len(eventos(ejecucion, "rechazo")) == 1
    assert any(r["es_error"] and "mesa de trabajo" in r["texto"] for r in resultados_de(ejecucion, "escribir_pieza"))
    assert any(r["es_error"] for r in resultados_de(ejecucion, "dar_por_terminada"))
    assert any(not r["es_error"] for r in resultados_de(ejecucion, "anotar_en_cuaderno"))

    dia1 = [json.loads(l) for l in (ejecucion.carpeta / "dias" / "001" / "mensajes.jsonl").read_text().splitlines()]
    assert any(m["role"] == "user" and m["content"] == RECORDATORIO for m in dia1)
    assert list((ejecucion.carpeta / "lecturas").glob("dia-001-*.md"))
    assert (ejecucion.carpeta / "cuaderno.md").exists() and (ejecucion.carpeta / "bitacora_tecnica.md").exists()

    primeras = {}
    for llamada in proveedor.llamadas:
        primeras.setdefault(llamada["dia"], llamada)
    assert primeras[1]["sistema"] == primeras[4]["sistema"] and primeras[1]["herramientas"] == primeras[4]["herramientas"]
    assert ejecucion.estado["coste"]["usd"] > 0


def test_terminar_la_obra(cfg, tmp_path):
    cfg.condiciones |= {"dias_minimos": 1, "proporcion_palabras": 0.0}
    guion = escribir_guion(tmp_path / "guion", {1: [
        respuesta(uso("actualizar_plan", PLAN)),
        respuesta(uso("revisar_pieza", {"id": "personajes", "cambios": [{"buscar": "LA HERMANA", "reemplazar": "LA HERMANA\n\nDON PANCRACIO, abogado"}], "nota": ""})),
        respuesta(uso("escribir_pieza", {"id": "a1-gabinete", "acto": 1, "cuadro": 1, "orden": 10, "titulo": "Gabinete", "texto": ACTO_1 + "\n\nHERMANA. Pues sal, que hace una tarde de oro.", "nota": ""})),
        respuesta(uso("leer_en_voz_alta", {"oyentes": ["madre"], "piezas": ["*"], "palabras_previas": ""})),
        respuesta(uso("dar_por_terminada", {"decision": "terminada", "titulo": "La piedra oscura", "subtitulo": "Drama epéntico", "justificacion": "Ya no le sobra nada."})),
        respuesta(uso("terminar_jornada", {"resumen": "Terminada.", "animo": "exaltado", "plan_manana": ""})),
    ]})
    ejecucion = Ejecucion.nueva(cfg, ClienteGuion(guion), "final")
    assert ejecucion.correr() == "terminada"
    obra = (ejecucion.carpeta / "obra_final.md").read_text()
    assert '"La piedra oscura"' in obra and '"terminada"' in obra
    assert "## Personajes" in obra and "## Acto primero" in obra and "DON PANCRACIO" in obra
    assert ejecucion.estado["fin"]["titulo"] == "La piedra oscura" and ejecucion.estado["dia"] == 1


def test_reanudar_repite_el_dia_a_medias(cfg, tmp_path):
    guion = escribir_guion(tmp_path / "guion", {
        1: [respuesta(uso("escribir_pieza", {"id": "a2-casino", "acto": 2, "cuadro": 1, "orden": 10, "titulo": "El Casino", "texto": "SOCIO. Bola negra.", "nota": ""}))],
        2: [respuesta(uso("anotar_en_cuaderno", {"tipo": "idea", "texto": "Nota que se perderá.", "pieza": "", "resuelve": []})), {"error": "Fatal"}],
    })
    ejecucion = Ejecucion.nueva(cfg, ClienteGuion(guion), "reanudar")
    with pytest.raises(RuntimeError):
        ejecucion.correr()
    assert ejecucion.estado["dia_abierto"] == 2
    assert "Nota que se perderá." in (ejecucion.carpeta / "cuaderno.jsonl").read_text()

    reabierta = Ejecucion.abrir(ejecucion.carpeta, ClienteGuion(escribir_guion(tmp_path / "guion2", {})))
    reabierta.correr(1)
    assert reabierta.estado["dia"] == 2 and reabierta.estado["dia_abierto"] is None
    assert "Nota que se perderá." not in (reabierta.carpeta / "cuaderno.jsonl").read_text()
    assert eventos(reabierta, "reanudacion")
    assert Manuscrito(reabierta.carpeta, cfg.limites).pieza("a2-casino").version == 1


def test_nueva_no_pisa_una_ejecucion_anterior(cfg, tmp_path):
    Ejecucion.nueva(cfg, ClienteGuion(escribir_guion(tmp_path / "g1", {})), "historico")
    with pytest.raises(FileExistsError):
        Ejecucion.nueva(cfg, ClienteGuion(escribir_guion(tmp_path / "g2", {})), "historico")


def test_el_resumen_del_dia_pasa_el_filtro_del_cuaderno(cfg, tmp_path):
    guion = escribir_guion(tmp_path / "guion", {1: [
        respuesta(uso("terminar_jornada", {"resumen": "Evaluar_estado dice que falta extensión.", "animo": "cansado", "plan_manana": ""})),
        respuesta(uso("terminar_jornada", {"resumen": "Dejo reposar la obra.", "animo": "cansado", "plan_manana": ""})),
    ]})
    ejecucion = Ejecucion.nueva(cfg, ClienteGuion(guion), "resumen")
    ejecucion.correr(1)
    entradas = [json.loads(l) for l in (ejecucion.carpeta / "cuaderno.jsonl").read_text().splitlines()]
    assert [e["texto"] for e in entradas if e["tipo"] == "diario"] == ["Dejo reposar la obra."]


def test_cada_ejecucion_apunta_la_version_del_codigo(cfg, tmp_path):
    ejecucion = Ejecucion.nueva(cfg, ClienteGuion(escribir_guion(tmp_path / "guion", {})), "version")
    ejecucion.correr(1)
    inicio, sesion = eventos(ejecucion, "inicio_ejecucion")[0], eventos(ejecucion, "sesion")[0]
    assert inicio["datos"]["codigo"] and inicio["datos"]["codigo"] == sesion["datos"]["codigo"]


@pytest.mark.parametrize("solo_ultimo_dia", [False, True])
def test_aparcarla_es_decision_suya(cfg, tmp_path, solo_ultimo_dia):
    cfg.condiciones["aparcar_solo_ultimo_dia"] = solo_ultimo_dia
    guion = escribir_guion(tmp_path / "guion", {1: [
        respuesta(uso("dar_por_terminada", {"decision": "aparcada", "titulo": "La bola negra", "subtitulo": "", "justificacion": "Que repose en el cajón."})),
        respuesta(uso("terminar_jornada", {"resumen": "La guardo.", "animo": "tranquilo", "plan_manana": ""})),
    ]})
    ejecucion = Ejecucion.nueva(cfg, ClienteGuion(guion), "aparcar")
    ejecucion.correr(1)
    assert (ejecucion.estado["fin"] or {}).get("decision") == (None if solo_ultimo_dia else "aparcada")
