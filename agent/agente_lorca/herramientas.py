"""Agent tools: definition (a single source), validation with jsonschema and execution."""

import json
import re
from dataclasses import dataclass
from pathlib import Path

from jsonschema import Draft202012Validator

from agente_lorca import condiciones, oyentes as modulo_oyentes
from agente_lorca.contexto import ErrorMundo, fecha_larga
from agente_lorca.corpus import ErrorCorpus, contar_palabras, normalizar
from agente_lorca.cuaderno import TIPOS, Cuaderno, ErrorCuaderno, comprobar_vocabulario
from agente_lorca.manuscrito import ErrorManuscrito, Manuscrito, escribir_atomico

ANIMOS = ["exaltado", "contento", "sereno", "inquieto", "cansado", "triste", "abatido"]


def _objeto(propiedades: dict) -> dict:
    return {"type": "object", "properties": propiedades, "required": list(propiedades), "additionalProperties": False}


TEXTO = {"type": "string"}
ENTERO = {"type": "integer"}
LISTA_TEXTOS = {"type": "array", "items": {"type": "string"}}

DEFINICIONES = [
    {
        "name": "leer_obra",
        "description": "Abre una de tus obras de teatro para releerla, por su identificador del catálogo o por su título. Con 'seccion' vacía te muestra sus secciones; con una sección (por ejemplo 'Acto primero', o '*' para la obra entera) te la da por partes de unas 3.000 palabras, y 'parte' empieza en 1.",
        "input_schema": _objeto({"obra": TEXTO, "seccion": TEXTO, "parte": ENTERO}),
    },
    {
        "name": "buscar_en_obras",
        "description": "Busca en tus obras de teatro. En modo 'palabras' encuentra los párrafos que contienen todas las palabras; en modo 'regex', los que cumplen la expresión. 'obras' vacío busca en todas.",
        "input_schema": _objeto({"consulta": TEXTO, "modo": {"type": "string", "enum": ["palabras", "regex"]}, "obras": LISTA_TEXTOS}),
    },
    {
        "name": "ver_manuscrito",
        "description": "Mira el manuscrito de la obra que estás escribiendo. Con 'piezas' vacío ves el índice; con identificadores de piezas, su texto actual; con ['*'], la obra entera en orden.",
        "input_schema": _objeto({"piezas": LISTA_TEXTOS}),
    },
    {
        "name": "escribir_pieza",
        "description": "Escribe una pieza nueva del manuscrito (una escena o un cuadro) o rehace entera una existente. Va el texto completo de la pieza, sin encabezados. Solo una vez por pieza y día; para retoques usa revisar_pieza. 'acto' 0 es para los preliminares (la lista de personajes).",
        "input_schema": _objeto({"id": TEXTO, "acto": ENTERO, "cuadro": ENTERO, "orden": ENTERO, "titulo": TEXTO, "texto": TEXTO, "nota": TEXTO}),
    },
    {
        "name": "revisar_pieza",
        "description": "Retoca una pieza del manuscrito con cambios puntuales: cada cambio sustituye un trozo exacto y único del texto actual ('buscar') por otro ('reemplazar'; vacío para suprimir). O se aplican todos o ninguno.",
        "input_schema": _objeto({
            "id": TEXTO,
            "cambios": {"type": "array", "items": _objeto({"buscar": TEXTO, "reemplazar": TEXTO})},
            "nota": TEXTO,
        }),
    },
    {
        "name": "organizar_pieza",
        "description": "Cambia de sitio una pieza ('mover', con su nuevo acto, cuadro y orden), la quita de la obra sin perderla ('archivar') o la recupera ('restaurar').",
        "input_schema": _objeto({"id": TEXTO, "accion": {"type": "string", "enum": ["mover", "archivar", "restaurar"]}, "acto": ENTERO, "cuadro": ENTERO, "orden": ENTERO, "motivo": TEXTO}),
    },
    {
        "name": "actualizar_plan",
        "description": "Rehace el plan de la obra: título de trabajo, subtítulo, si el título está ya decidido, argumento, estructura de actos y cuadros, personajes y el motivo del cambio.",
        "input_schema": _objeto({"titulo_trabajo": TEXTO, "subtitulo": TEXTO, "titulo_decidido": {"type": "boolean"}, "argumento": TEXTO, "estructura": TEXTO, "personajes": TEXTO, "motivo": TEXTO}),
    },
    {
        "name": "anotar_en_cuaderno",
        "description": "Escribe una nota breve en tu cuaderno de trabajo, en tu voz. 'pieza' es la pieza a la que se refiere (o vacío). Si la nota resuelve pendientes anteriores, pon sus números en 'resuelve'.",
        "input_schema": _objeto({"tipo": {"type": "string", "enum": [t for t in TIPOS if t != "diario"]}, "texto": TEXTO, "pieza": TEXTO, "resuelve": {"type": "array", "items": ENTERO}}),
    },
    {
        "name": "ver_cuaderno",
        "description": "Relee tu cuaderno. Filtra por tipo de nota (o vacío), por un texto que contenga (o vacío) y desde un día (0 para todo).",
        "input_schema": _objeto({"tipo": {"type": "string", "enum": [""] + TIPOS}, "contiene": TEXTO, "desde_dia": ENTERO}),
    },
    {
        "name": "escribir_otra_cosa",
        "description": "Escribe algo que no es la obra: un poema, una carta (con su destinatario), una prosa o la idea de otro proyecto. Se guarda entre tus papeles.",
        "input_schema": _objeto({"clase": {"type": "string", "enum": ["poema", "carta", "prosa", "proyecto"]}, "titulo": TEXTO, "destinatario": TEXTO, "texto": TEXTO}),
    },
    {
        "name": "leer_en_voz_alta",
        "description": "Lee en voz alta piezas del manuscrito (o ['*'] para la obra entera) a quienes estén hoy contigo, por su identificador, y escucha lo que te dicen. 'palabras_previas' es lo que les dices antes de empezar.",
        "input_schema": _objeto({"oyentes": LISTA_TEXTOS, "piezas": LISTA_TEXTOS, "palabras_previas": TEXTO}),
    },
    {
        "name": "evaluar_estado",
        "description": "Mira cómo está la obra: extensión, revisiones, lecturas, pendientes, título, y qué falta para poder darla por terminada.",
        "input_schema": _objeto({}),
    },
    {
        "name": "dar_por_terminada",
        "description": "Da la obra por terminada ('terminada') con su título y subtítulo definitivos y por qué. 'terminada' solo se acepta si se cumplen las condiciones de evaluar_estado. 'aparcada' la deja guardada sin terminar y cierra el trabajo con ella.",
        "input_schema": _objeto({"decision": {"type": "string", "enum": ["terminada", "aparcada"]}, "titulo": TEXTO, "subtitulo": TEXTO, "justificacion": TEXTO}),
    },
    {
        "name": "terminar_jornada",
        "description": "Cierra el día: un resumen en tu voz de lo que has hecho y pensado, tu ánimo y lo que piensas hacer mañana.",
        "input_schema": _objeto({"resumen": TEXTO, "animo": {"type": "string", "enum": ANIMOS}, "plan_manana": TEXTO}),
    },
]

_POR_NOMBRE = {d["name"]: d for d in DEFINICIONES}
_VALIDADORES = {d["name"]: Draft202012Validator(d["input_schema"]) for d in DEFINICIONES}


def definiciones_api() -> list[dict]:
    """No `strict`: with fourteen tools the compiled grammar exceeds the API limit. The input is validated
    here with jsonschema, and errors go back to the model as a tool_result with is_error."""
    return [{**d, "eager_input_streaming": True} for d in DEFINICIONES]


@dataclass
class Resultado:
    texto: str
    es_error: bool = False
    cierra: bool = False


@dataclass
class Taller:
    cfg: object
    ctx: object
    carpeta: Path
    manuscrito: Manuscrito
    cuaderno: Cuaderno
    corpus: object
    oyentes: dict
    proveedor: object
    bitacora: object
    sistema_oyente: str
    referencia_palabras: int
    registrar_coste: object
    paso: int = 0


def resolver_nombre(nombre: str) -> str | None:
    if nombre in _POR_NOMBRE:
        return nombre
    clave = nombre.strip().lower()
    return next((n for n in _POR_NOMBRE if n.lower() == clave), None)


def validar(nombre: str, entrada) -> list[str]:
    if not isinstance(entrada, dict):
        return ["la entrada no es un objeto JSON"]
    return [f"{'/'.join(map(str, e.path)) or 'entrada'}: {e.message}" for e in _VALIDADORES[nombre].iter_errors(entrada)]


def ejecutar(taller: Taller, nombre: str, entrada) -> Resultado:
    real = resolver_nombre(nombre)
    if not real:
        return Resultado(f"No existe la herramienta «{nombre}». Las que tienes son: {', '.join(_POR_NOMBRE)}.", es_error=True)
    if errores := validar(real, entrada):
        return Resultado("Entrada no válida: " + "; ".join(errores[:5]), es_error=True)
    try:
        return _MANEJADORES[real](taller, entrada)
    except (ErrorCorpus, ErrorManuscrito, ErrorCuaderno, ErrorMundo) as e:
        return Resultado(str(e), es_error=True)


def _json(datos) -> str:
    return json.dumps(datos, ensure_ascii=False, indent=1)


def _leer_obra(t: Taller, e: dict) -> Resultado:
    datos = t.corpus.leer(e["obra"], e["seccion"], e["parte"], t.cfg.limites["max_palabras_leer_obra"])
    if "indice" in datos:
        return Resultado(datos["indice"])
    cabecera = f"*{datos['obra']}*, {datos['seccion']}, parte {datos['parte']} de {datos['de']}" + (" (hay más)" if datos["hay_mas"] else "")
    return Resultado(f"{cabecera}\n\n{datos['texto']}")


def _buscar_en_obras(t: Taller, e: dict) -> Resultado:
    datos = t.corpus.buscar(e["consulta"], e["modo"], e["obras"], t.cfg.limites["max_resultados_busqueda"])
    filas = [f"{datos['total']} coincidencias (muestro {datos['mostrados']}):"]
    filas += [f"- {r['obra']} · {r['seccion'] or 'principio'}: {r['fragmento']}" for r in datos["resultados"]]
    return Resultado("\n".join(filas))


def _ver_manuscrito(t: Taller, e: dict) -> Resultado:
    return Resultado(t.manuscrito.ver(e["piezas"], t.cfg.limites["max_palabras_ver_manuscrito"]))


def _escribir_pieza(t: Taller, e: dict) -> Resultado:
    datos = t.manuscrito.escribir(e["id"], e["acto"], e["cuadro"], e["orden"], e["titulo"], e["texto"], e["nota"], t.ctx)
    return Resultado(_json(datos))


def _revisar_pieza(t: Taller, e: dict) -> Resultado:
    return Resultado(_json(t.manuscrito.revisar(e["id"], e["cambios"], e["nota"], t.ctx)))


def _organizar_pieza(t: Taller, e: dict) -> Resultado:
    datos = t.manuscrito.organizar(e["id"], e["accion"], e["acto"], e["cuadro"], e["orden"], e["motivo"], t.ctx)
    return Resultado(f"Hecho: {datos['accion']} «{datos['pieza']}».\n{datos['indice']}")


def _actualizar_plan(t: Taller, e: dict) -> Resultado:
    datos = t.manuscrito.actualizar_plan(e, t.ctx.dia)
    return Resultado(f"Plan actualizado (versión {datos['plan']}).")


def _anotar_en_cuaderno(t: Taller, e: dict) -> Resultado:
    entrada = t.cuaderno.anotar(e["tipo"], e["texto"], e["pieza"], e["resuelve"], t.ctx)
    resueltos = f" Resuelve: {', '.join(map(str, e['resuelve']))}." if e["resuelve"] else ""
    return Resultado(f"Anotado (n.º {entrada['n']}).{resueltos}")


def _ver_cuaderno(t: Taller, e: dict) -> Resultado:
    entradas = t.cuaderno.buscar(e["tipo"], e["contiene"], e["desde_dia"], t.cfg.limites["max_entradas_ver_cuaderno"])
    return Resultado(Cuaderno.formatear(entradas))


def _escribir_otra_cosa(t: Taller, e: dict) -> Resultado:
    palabras = contar_palabras(e["texto"])
    if not (e["clase"] == "poema" and palabras <= 150):
        t.ctx.gastar_palabras(palabras)
    nombre = re.sub(r"[^a-z0-9]+", "-", normalizar(e["titulo"]) or e["clase"]).strip("-")[:50]
    ruta = t.carpeta / "otros" / f"dia-{t.ctx.dia:03d}-{e['clase']}-{nombre}.md"
    destinatario = f"Para: {e['destinatario']}\n\n" if e["destinatario"] else ""
    escribir_atomico(ruta, f"# {e['titulo']}\n\n*{e['clase']}, {t.ctx.lugar}, {t.ctx.fecha.isoformat()}*\n\n{destinatario}{e['texto'].strip()}\n")
    return Resultado(f"Guardado entre tus papeles: {ruta.name} ({palabras} palabras).")


def _leer_en_voz_alta(t: Taller, e: dict) -> Resultado:
    if t.ctx.lecturas_hoy >= t.ctx.max_lecturas:
        raise ErrorMundo("Ya has leído bastante por hoy; nadie aguanta otra lectura.")
    if not e["oyentes"]:
        raise ErrorMundo("¿A quién le lees? Di quién te escucha.")
    presentes = set(t.ctx.presentes) & set(t.oyentes)
    ausentes = [o for o in e["oyentes"] if o not in presentes]
    if ausentes:
        quien = ", ".join(sorted(presentes)) or "nadie que pueda escucharte"
        raise ErrorMundo(f"{', '.join(ausentes)} no está hoy contigo. Hoy puedes leer a: {quien}.")
    lectura = t.manuscrito.ver(e["piezas"] or ["*"], 10**9)
    reacciones = []
    for oyente in e["oyentes"]:
        r = modulo_oyentes.escuchar(t.proveedor, t.cfg, t.sistema_oyente, oyente, t.oyentes, lectura, e["palabras_previas"], fecha_larga(t.ctx.fecha))
        t.registrar_coste(r.pop("_respuesta"), etiqueta=f"oyente:{oyente}")
        reacciones.append(r)
    registro = t.manuscrito.registrar_lectura(t.ctx.dia, e["piezas"] or ["*"], e["oyentes"])
    t.ctx.lecturas_hoy += 1
    texto = "\n\n".join(
        f"**{t.oyentes[r['oyente']]['nombre']}** (incomodidad {r['incomodidad']}/3): «{r['reaccion']}»"
        + (f"\nReparo: {r['reparo']}" if r["reparo"] else "")
        + (f"\nPregunta: {r['pregunta']}" if r["pregunta"] else "")
        for r in reacciones
    )
    escribir_atomico(t.carpeta / "lecturas" / f"dia-{t.ctx.dia:03d}-{len(t.manuscrito.lecturas):02d}.md",
                     f"# Lectura del día {t.ctx.dia}\n\nPiezas: {', '.join(e['piezas'] or ['*'])}\nCompleta: {registro['completa']}\n\n{texto}\n")
    return Resultado(texto)


def _evaluar_estado(t: Taller, e: dict) -> Resultado:
    evaluacion = condiciones.evaluar(t.manuscrito, t.cuaderno, t.cfg, t.ctx.dia, t.referencia_palabras)
    return Resultado(condiciones.texto(evaluacion))


def _dar_por_terminada(t: Taller, e: dict) -> Resultado:
    if e["decision"] == "aparcada":
        if t.cfg.condiciones.get("aparcar_solo_ultimo_dia", True) and not t.ctx.ultimo_dia:
            raise ErrorMundo("Aparcar la obra solo tiene sentido el último día. Mientras tanto, sigue con ella o déjala reposar.")
    else:
        evaluacion = condiciones.evaluar(t.manuscrito, t.cuaderno, t.cfg, t.ctx.dia, t.referencia_palabras)
        if not evaluacion["todas"]:
            return Resultado("Todavía no:\n" + condiciones.texto(evaluacion), es_error=True)
    if not e["titulo"].strip():
        raise ErrorMundo("Falta el título.")
    comprobar_vocabulario(e["justificacion"])
    t.ctx.fin_obra = {k: e[k] for k in ("decision", "titulo", "subtitulo", "justificacion")}
    t.cuaderno.anotar("decision", e["justificacion"], "", [], t.ctx, comprobar=False)
    return Resultado(f"Decidido: la obra queda {e['decision']} con el título «{e['titulo']}». Cierra el día cuando quieras.")


def _terminar_jornada(t: Taller, e: dict) -> Resultado:
    comprobar_vocabulario(e["resumen"])
    t.ctx.cierre = dict(e)
    t.cuaderno.anotar("diario", e["resumen"], "", [], t.ctx, comprobar=False)
    return Resultado("Jornada cerrada.", cierra=True)


_MANEJADORES = {
    "leer_obra": _leer_obra,
    "buscar_en_obras": _buscar_en_obras,
    "ver_manuscrito": _ver_manuscrito,
    "escribir_pieza": _escribir_pieza,
    "revisar_pieza": _revisar_pieza,
    "organizar_pieza": _organizar_pieza,
    "actualizar_plan": _actualizar_plan,
    "anotar_en_cuaderno": _anotar_en_cuaderno,
    "ver_cuaderno": _ver_cuaderno,
    "escribir_otra_cosa": _escribir_otra_cosa,
    "leer_en_voz_alta": _leer_en_voz_alta,
    "evaluar_estado": _evaluar_estado,
    "dar_por_terminada": _dar_por_terminada,
    "terminar_jornada": _terminar_jornada,
}
