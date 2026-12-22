"""A simulated day: one conversation with the model, append-only, until it closes the day."""

import json
from dataclasses import dataclass

from agente_lorca import herramientas
from agente_lorca.proveedor import a_dict, campo, para_eco, tipo

RECORDATORIO = "(Si has terminado por hoy, cierra la jornada con terminar_jornada. Si no, sigue con lo tuyo.)"
AVISO_LUZ = "(Empieza a irse la luz: la jornada se acaba pronto.)"
MAX_REINTENTOS_JSON = 2
MAX_RECORDATORIOS = 2


@dataclass
class ResultadoJornada:
    motivo: str
    pasos: int
    usd: float


class Jornada:
    def __init__(self, taller: herramientas.Taller, sistema: list, definiciones: list, esfuerzo: str, guardar_mensaje, coste_actual, presupuesto: float):
        self.t = taller
        self.sistema = sistema
        self.definiciones = definiciones
        self.esfuerzo = esfuerzo
        self.guardar_mensaje = guardar_mensaje
        self.coste_actual = coste_actual
        self.presupuesto = presupuesto
        self.usd = 0.0

    def _log(self, tipo_evento: str, **datos):
        return self.t.bitacora.evento(tipo_evento, self.t.ctx.dia, self.t.paso, **datos)

    def _pedir(self, mensajes: list, max_tokens: int):
        cfg = self.t.cfg.modelo
        reintentos_json = 0
        rechazos = 0
        while True:
            self._log("peticion", mensajes=len(mensajes), max_tokens=max_tokens, esfuerzo=self.esfuerzo)
            try:
                r = self.t.proveedor.enviar(sistema=self.sistema, herramientas=self.definiciones, mensajes=mensajes, esfuerzo=self.esfuerzo, max_tokens=max_tokens)
            except ValueError as e:
                reintentos_json += 1
                self._log("reintento", motivo="json_invalido", error=str(e), intento=reintentos_json)
                if reintentos_json > MAX_REINTENTOS_JSON:
                    return None, "error_json"
                continue
            self.usd += self.t.registrar_coste(r, etiqueta="agente")
            if r.stop_reason == "refusal":
                rechazos += 1
                self._log("rechazo", detalles=r.stop_details, intento=rechazos)
                if rechazos > 1:
                    return None, "rechazo"
                continue
            hay_herramientas = any(tipo(b) == "tool_use" for b in r.contenido)
            if r.stop_reason == "max_tokens" and hay_herramientas:
                if max_tokens >= cfg["max_tokens_tope"]:
                    return None, "max_tokens"
                max_tokens = min(max_tokens * 2, cfg["max_tokens_tope"])
                self._log("reintento", motivo="max_tokens", nuevo_max_tokens=max_tokens)
                continue
            return r, None

    def _registrar_bloques(self, contenido: list) -> None:
        for b in contenido:
            match tipo(b):
                case "thinking":
                    if texto := campo(b, "thinking", ""):
                        self._log("pensamiento", texto=texto)
                case "text":
                    if texto := campo(b, "text", ""):
                        self._log("texto", texto=texto)
                case "tool_use":
                    self._log("herramienta", nombre=campo(b, "name"), entrada=campo(b, "input"), id=campo(b, "id"))

    def correr(self, mensaje_inicial: str) -> ResultadoJornada:
        ctx = self.t.ctx
        max_pasos = self.t.cfg.limites["max_pasos_dia"]
        max_tokens = self.t.cfg.modelo["max_tokens"]
        mensajes = [{"role": "user", "content": mensaje_inicial}]
        self.guardar_mensaje(mensajes[0])
        recordatorios = 0
        ultimo_texto = ""
        motivo = "max_pasos"
        while self.t.paso < max_pasos:
            if self.coste_actual() >= self.presupuesto:
                motivo = "presupuesto"
                break
            self.t.paso += 1
            r, fallo = self._pedir(mensajes, max_tokens)
            if fallo:
                motivo = fallo
                break
            eco = para_eco(r.contenido)
            self._registrar_bloques(eco)
            mensajes.append({"role": "assistant", "content": eco})
            self.guardar_mensaje({"role": "assistant", "content": [a_dict(b) for b in r.contenido]})
            textos = [campo(b, "text", "") for b in eco if tipo(b) == "text"]
            ultimo_texto = textos[-1] if textos else ultimo_texto
            usos = [b for b in eco if tipo(b) == "tool_use"]
            if not usos:
                if recordatorios < MAX_RECORDATORIOS:
                    recordatorios += 1
                    aviso = {"role": "user", "content": RECORDATORIO}
                    mensajes.append(aviso)
                    self.guardar_mensaje(aviso)
                    continue
                motivo = "sin_cierre"
                break
            resultados = []
            for uso in usos:
                nombre, entrada = campo(uso, "name"), campo(uso, "input")
                res = herramientas.ejecutar(self.t, nombre, entrada)
                self._log("resultado", nombre=nombre, es_error=res.es_error, texto=res.texto)
                if res.cierra:
                    continue
                resultados.append({"type": "tool_result", "tool_use_id": campo(uso, "id"), "content": res.texto, **({"is_error": True} if res.es_error else {})})
            if ctx.cierre:
                motivo = "cerrada"
                break
            if self.t.paso == max_pasos - 3:
                resultados.append({"type": "text", "text": AVISO_LUZ})
            if not resultados:
                resultados = [{"type": "text", "text": RECORDATORIO}]
            respuesta_usuario = {"role": "user", "content": resultados}
            mensajes.append(respuesta_usuario)
            self.guardar_mensaje(respuesta_usuario)

        if not ctx.cierre:
            resumen = ultimo_texto.strip()[:600] or {"presupuesto": "El dinero se ha acabado por hoy.", "rechazo": "Hoy no ha salido nada.", "error_json": "Hoy no ha salido nada.", "max_tokens": "Hoy no ha salido nada."}.get(motivo, "Se acabó el día sin cerrarlo.")
            ctx.cierre = {"resumen": resumen, "animo": "cansado", "plan_manana": ""}
            self.t.cuaderno.anotar("diario", resumen, "", [], ctx, comprobar=False)
        return ResultadoJornada(motivo=motivo, pasos=self.t.paso, usd=round(self.usd, 6))


def mensaje_a_json(mensaje: dict) -> str:
    contenido = mensaje["content"]
    if isinstance(contenido, list):
        contenido = [a_dict(b) for b in contenido]
    return json.dumps({"role": mensaje["role"], "content": contenido}, ensure_ascii=False)
