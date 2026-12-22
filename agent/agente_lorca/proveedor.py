"""Response providers: the real Anthropic client and a scripted client for testing at no cost."""

import json
import time
from dataclasses import dataclass
from pathlib import Path

import anthropic


def tipo(bloque) -> str:
    return bloque["type"] if isinstance(bloque, dict) else bloque.type


def campo(bloque, nombre: str, defecto=None):
    if isinstance(bloque, dict):
        return bloque.get(nombre, defecto)
    return getattr(bloque, nombre, defecto)


def a_dict(bloque) -> dict:
    return bloque if isinstance(bloque, dict) else bloque.model_dump(mode="json", exclude_none=True)


def para_eco(contenido: list) -> list:
    """Blocks sent back to the model. After a mid-response fallback, the thinking and tool_use blocks before
    the last fallback block are omitted (the text blocks and everything after it are kept)."""
    marcas = [i for i, b in enumerate(contenido) if tipo(b) == "fallback"]
    if not marcas:
        return list(contenido)
    limite = marcas[-1]
    return [
        b for i, b in enumerate(contenido)
        if tipo(b) != "fallback" and not (i < limite and tipo(b) in ("thinking", "redacted_thinking", "tool_use"))
    ]


@dataclass
class Respuesta:
    contenido: list
    stop_reason: str
    stop_details: dict | None
    usage: dict
    modelo: str
    request_id: str | None
    ms: int
    fallback: bool
    texto: str = ""


class ClienteAnthropic:
    def __init__(self, cfg):
        self.cfg = cfg
        self.client = anthropic.Anthropic(max_retries=4)

    def empezar_dia(self, n: int) -> None:
        pass

    def enviar(self, *, sistema: list, herramientas: list, mensajes: list, esfuerzo: str, max_tokens: int) -> Respuesta:
        parametros = {
            "model": self.cfg.modelo["agente"],
            "max_tokens": max_tokens,
            "system": sistema,
            "tools": herramientas,
            "messages": mensajes,
            "thinking": {"type": "adaptive", "display": "summarized"},
            "output_config": {"effort": esfuerzo},
            "cache_control": {"type": "ephemeral"},
        }
        if self.cfg.modelo["fallback_servidor"]:
            parametros |= {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}
        inicio = time.monotonic()
        with self.client.beta.messages.stream(**parametros) as stream:
            for _ in stream:
                pass
            mensaje = stream.get_final_message()
        usage = mensaje.usage.model_dump(mode="json", exclude_none=True)
        iteraciones = usage.get("iterations") or []
        return Respuesta(
            contenido=list(mensaje.content),
            stop_reason=mensaje.stop_reason,
            stop_details=mensaje.stop_details.model_dump(mode="json") if getattr(mensaje, "stop_details", None) else None,
            usage=usage,
            modelo=mensaje.model,
            request_id=getattr(mensaje, "_request_id", None),
            ms=int((time.monotonic() - inicio) * 1000),
            fallback=any(tipo(b) == "fallback" for b in mensaje.content) or any(it.get("type") == "fallback_message" for it in iteraciones),
        )

    def estructurado(self, *, modelo: str, sistema: str, contenido: list, esquema: dict, esfuerzo: str, max_tokens: int, etiqueta: str) -> Respuesta:
        inicio = time.monotonic()
        mensaje = self.client.messages.create(
            model=modelo,
            max_tokens=max_tokens,
            system=sistema,
            messages=[{"role": "user", "content": contenido}],
            output_config={"format": {"type": "json_schema", "schema": esquema}, "effort": esfuerzo},
        )
        texto = next((b.text for b in mensaje.content if b.type == "text"), "")
        return Respuesta(
            contenido=list(mensaje.content),
            stop_reason=mensaje.stop_reason,
            stop_details=mensaje.stop_details.model_dump(mode="json") if getattr(mensaje, "stop_details", None) else None,
            usage=mensaje.usage.model_dump(mode="json", exclude_none=True),
            modelo=mensaje.model,
            request_id=getattr(mensaje, "_request_id", None),
            ms=int((time.monotonic() - inicio) * 1000),
            fallback=False,
            texto=texto,
        )


class ClienteGuion:
    """Returns responses saved in guiones/dia_NNN.json. Each response is an object with 'contenido',
    'stop_reason' and optionally 'usage'; {"error": "ValueError"} simulates JSON that cannot be parsed,
    {"error": "Fatal"} an unexpected failure, and "max_tokens_minimo" a truncated response if max_tokens is lower.
    When a day's script runs out, it closes the day."""

    def __init__(self, carpeta: Path, modelo: str = "guion"):
        self.carpeta = Path(carpeta)
        self.modelo = modelo
        self.cola: list = []
        self.dia = 0
        self.llamadas: list[dict] = []

    def empezar_dia(self, n: int) -> None:
        self.dia = n
        ruta = self.carpeta / f"dia_{n:03d}.json"
        self.cola = json.loads(ruta.read_text())["respuestas"] if ruta.exists() else []

    def enviar(self, *, sistema: list, herramientas: list, mensajes: list, esfuerzo: str, max_tokens: int) -> Respuesta:
        self.llamadas.append({"dia": self.dia, "sistema": json.dumps(sistema, ensure_ascii=False), "herramientas": json.dumps(herramientas, ensure_ascii=False), "mensajes": len(mensajes), "max_tokens": max_tokens})
        if not self.cola:
            r = {"contenido": [{"type": "tool_use", "id": f"cierre-{self.dia}", "name": "terminar_jornada",
                                "input": {"resumen": "Día tranquilo.", "animo": "sereno", "plan_manana": ""}}],
                 "stop_reason": "tool_use"}
        elif (minimo := self.cola[0].get("max_tokens_minimo")) and max_tokens < minimo:
            return Respuesta([{"type": "tool_use", "id": "cortado", "name": "escribir_pieza", "input": {}}], "max_tokens", None, {"input_tokens": 10, "output_tokens": max_tokens}, self.modelo, None, 1, False)
        else:
            r = self.cola.pop(0)
        match r.get("error"):
            case "ValueError":
                raise ValueError("JSON de herramienta imposible de interpretar (simulado)")
            case "Fatal":
                raise RuntimeError("Fallo inesperado (simulado)")
        return Respuesta(
            contenido=r["contenido"],
            stop_reason=r["stop_reason"],
            stop_details=r.get("stop_details"),
            usage=r.get("usage", {"input_tokens": 1000, "output_tokens": 200}),
            modelo=self.modelo,
            request_id=None,
            ms=1,
            fallback=any(b["type"] == "fallback" for b in r["contenido"]),
        )

    def estructurado(self, *, modelo: str, sistema: str, contenido: list, esquema: dict, esfuerzo: str, max_tokens: int, etiqueta: str) -> Respuesta:
        reaccion = {"reaccion": f"Me ha gustado ({etiqueta}).", "reparo": "La escena se alarga.", "pregunta": "¿Y el padre qué dice?", "incomodidad": 1}
        return Respuesta([], "end_turn", None, {"input_tokens": 500, "output_tokens": 80}, self.modelo, None, 1, False, texto=json.dumps(reaccion, ensure_ascii=False))
