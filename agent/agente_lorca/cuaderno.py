"""Lorca's working notebook: the functional log, in his voice and dated."""

import json
import re
from datetime import date
from pathlib import Path

from agente_lorca.contexto import fecha_larga
from agente_lorca.corpus import contar_palabras

TIPOS = ["idea", "duda", "decision", "lectura", "titulo", "personaje", "pendiente", "diario", "otra"]
VOCABULARIO_TECNICO = re.compile(
    r"\b(herramientas?|agentes?|evaluador(?:es|as?)?|el sistema|modelos? de lenguaje|usuari[oa]s?|simulaci[oó]n|inteligencia artificial|IA|prompts?|tokens?|API|LLM|evaluar_estado|ver_manuscrito|escribir_pieza|revisar_pieza)\b",
    re.IGNORECASE,
)


class ErrorCuaderno(Exception):
    pass


def comprobar_vocabulario(texto: str) -> None:
    if m := VOCABULARIO_TECNICO.search(texto):
        raise ErrorCuaderno(f"«{m.group(0)}» no es una palabra de tu cuaderno: escribe como escribirías tú en 1936.")


class Cuaderno:
    def __init__(self, carpeta: Path, max_palabras: int):
        self.jsonl = Path(carpeta) / "cuaderno.jsonl"
        self.md = Path(carpeta) / "cuaderno.md"
        self.max_palabras = max_palabras

    def entradas(self) -> list[dict]:
        if not self.jsonl.exists():
            return []
        return [json.loads(l) for l in self.jsonl.read_text().splitlines() if l.strip()]

    def _reescribir(self, entradas: list[dict]) -> None:
        self.jsonl.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entradas))

    def anotar(self, tipo: str, texto: str, pieza: str, resuelve: list[int], ctx, comprobar: bool = True) -> dict:
        texto = texto.strip()
        if tipo not in TIPOS:
            raise ErrorCuaderno(f"Tipo de nota desconocido: {tipo}.")
        if comprobar:
            if not texto:
                raise ErrorCuaderno("La nota está vacía.")
            if contar_palabras(texto) > self.max_palabras:
                raise ErrorCuaderno(f"Las notas del cuaderno son breves: como mucho {self.max_palabras} palabras. Lo largo va en el manuscrito o en el plan.")
            comprobar_vocabulario(texto)
        entradas = self.entradas()
        abiertos = {e["n"]: e for e in entradas if e["tipo"] == "pendiente" and e["abierto"]}
        for n in resuelve:
            if n not in abiertos:
                raise ErrorCuaderno(f"No hay ningún pendiente abierto con el número {n}.")
        for n in resuelve:
            abiertos[n]["abierto"] = False
            abiertos[n]["resuelto_dia"] = ctx.dia
        entrada = {
            "n": len(entradas) + 1,
            "dia": ctx.dia,
            "fecha": ctx.fecha.isoformat(),
            "lugar": ctx.lugar,
            "tipo": tipo,
            "texto": texto,
            "pieza": pieza,
            "resuelve": resuelve,
            "abierto": tipo == "pendiente",
        }
        entradas.append(entrada)
        self._reescribir(entradas)
        return entrada

    def pendientes(self) -> list[dict]:
        return [e for e in self.entradas() if e["tipo"] == "pendiente" and e["abierto"]]

    def buscar(self, tipo: str, contiene: str, desde_dia: int, maximo: int) -> list[dict]:
        resultado = [
            e for e in self.entradas()
            if (not tipo or e["tipo"] == tipo) and (not contiene or contiene.lower() in e["texto"].lower()) and e["dia"] >= desde_dia
        ]
        return resultado[-maximo:]

    @staticmethod
    def formatear(entradas: list[dict]) -> str:
        if not entradas:
            return "(nada anotado)"
        filas = []
        for e in entradas:
            estado = " [abierto]" if e["tipo"] == "pendiente" and e["abierto"] else ""
            pieza = f" ({e['pieza']})" if e["pieza"] else ""
            filas.append(f"- n.º {e['n']}, día {e['dia']}, {e['tipo']}{pieza}{estado}: {e['texto']}")
        return "\n".join(filas)

    def renderizar(self) -> None:
        lineas = ["# Cuaderno de trabajo", ""]
        fecha_actual = None
        for e in self.entradas():
            if e["fecha"] != fecha_actual:
                fecha_actual = e["fecha"]
                lineas += ["", f"### {e['lugar']}, {fecha_larga(date.fromisoformat(fecha_actual))}", ""]
            marca = f"*({e['tipo']}{', ' + e['pieza'] if e['pieza'] else ''})*"
            resuelto = f" ~ resuelto el día {e['resuelto_dia']}" if e.get("resuelto_dia") else ""
            lineas.append(f"- {marca} {e['texto']}{resuelto}")
        self.md.write_text("\n".join(lineas) + "\n")
