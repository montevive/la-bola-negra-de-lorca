"""Technical log: one event per line in JSONL, plus its readable Markdown version."""

import json
from datetime import UTC, datetime
from pathlib import Path

TRUNCADO = 500


def truncar(valor, limite: int = TRUNCADO):
    texto = valor if isinstance(valor, str) else json.dumps(valor, ensure_ascii=False)
    return texto if len(texto) <= limite else texto[:limite] + f"... [+{len(texto) - limite} caracteres]"


class Bitacora:
    def __init__(self, carpeta: Path):
        self.jsonl = carpeta / "bitacora_tecnica.jsonl"
        self.md = carpeta / "bitacora_tecnica.md"

    def evento(self, tipo: str, dia: int, paso: int = 0, **datos) -> dict:
        registro = {
            "ts": datetime.now(UTC).isoformat(timespec="seconds"),
            "dia": dia,
            "paso": paso,
            "tipo": tipo,
            "datos": datos,
        }
        with self.jsonl.open("a") as f:
            f.write(json.dumps(registro, ensure_ascii=False, default=str) + "\n")
        return registro

    def eventos(self) -> list[dict]:
        if not self.jsonl.exists():
            return []
        return [json.loads(l) for l in self.jsonl.read_text().splitlines() if l.strip()]

    def renderizar(self) -> None:
        lineas = ["# Bitácora técnica", ""]
        dia_actual = None
        for e in self.eventos():
            if e["dia"] != dia_actual:
                dia_actual = e["dia"]
                lineas += ["", f"## Día {dia_actual}", ""]
            hora = e["ts"][11:19]
            d = e["datos"]
            lineas.append(f"- `{hora}` paso {e['paso']} · **{e['tipo']}** · {_resumen(e['tipo'], d)}")
        self.md.write_text("\n".join(lineas) + "\n")


def _resumen(tipo: str, d: dict) -> str:
    match tipo:
        case "inicio_dia":
            return f"{d.get('fecha')} · {d.get('tipo_dia')} · presentes: {', '.join(d.get('presentes', []))} · esfuerzo {d.get('esfuerzo')}"
        case "respuesta":
            t = d.get("tokens", {})
            return (f"{d.get('modelo')} · {d.get('stop_reason')} · {d.get('usd', 0):.4f} $ · "
                    f"entrada {t.get('entrada', 0)} / caché {t.get('cache_lectura', 0)} / "
                    f"escritura caché {t.get('cache_5m', 0) + t.get('cache_1h', 0)} / salida {t.get('salida', 0)} · "
                    f"{d.get('ms')} ms{' · FALLBACK' if d.get('fallback') else ''}")
        case "pensamiento":
            return truncar(d.get("texto", ""), 300).replace("\n", " ")
        case "texto":
            return truncar(d.get("texto", ""), 300).replace("\n", " ")
        case "herramienta":
            return f"`{d.get('nombre')}` {truncar(d.get('entrada', {}), 300)}"
        case "resultado":
            estado = "ERROR" if d.get("es_error") else "ok"
            return f"`{d.get('nombre')}` {estado}: {truncar(d.get('texto', ''), 300)}".replace("\n", " ")
        case "fin_dia":
            return f"{d.get('motivo')} · ánimo {d.get('animo')} · {d.get('palabras_hoy')} palabras nuevas · {d.get('usd_dia', 0):.4f} $ hoy · {d.get('usd_total', 0):.4f} $ en total"
        case _:
            return truncar(d, 300).replace("\n", " ")
