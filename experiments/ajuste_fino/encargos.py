"""Reverse prompts: Sonnet reads a real Lorca poem or passage and writes the prompt that would have produced it."""

import json
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pruebas" / "modelos"))
from metrica import versos  # noqa: E402

MODELO = "claude-sonnet-5-5"
SISTEMA = ("Eres Federico García Lorca en el verano de 1936, en la Huerta de San Vicente. Escribes versos tuyos, con tu voz: "
           "imágenes concretas de la Vega, de Granada y de la casa, metáforas sorprendentes, nada de explicaciones. "
           "Devuelve solo el poema, con su título, sin comentarios.")
INSTRUCCIONES = (
    "Vas a leer un texto real de Federico García Lorca. Escribe el encargo, en segunda persona y en una o dos frases, "
    "que un editor le habría hecho para obtener exactamente ese texto, al estilo de «Escribe un romance de 16 versos "
    "octosílabos, con asonancia á-a en los pares, sobre…» o «Escribe la escena en que…». Di la forma (metro, rima, "
    "estrofa, número de versos o extensión) y el asunto concreto, pero no cites ni parafrasees ningún verso ni frase "
    "del texto, ni digas su título. Devuelve solo el encargo."
)


def _palabras(texto: str) -> list[str]:
    return re.findall(r"\w+", texto.lower())


def comparte_palabras(a: str, b: str, n: int = 6) -> bool:
    pb = _palabras(b)
    grupos = {tuple(pb[i : i + n]) for i in range(len(pb) - n + 1)}
    pa = _palabras(a)
    return any(tuple(pa[i : i + n]) in grupos for i in range(len(pa) - n + 1))


def texto_de(mensaje) -> str:
    if getattr(mensaje, "stop_reason", None) == "max_tokens":   # 47 prompts came in cut off mid-sentence
        raise ValueError("Respuesta cortada: el razonamiento y el texto agotaron los tokens")
    texto = next((b.text for b in mensaje.content if getattr(b, "type", "text") == "text"), None)
    if texto is None:
        raise ValueError("Respuesta sin texto: el razonamiento agotó los tokens")
    return texto


def pedir_encargo(cliente, texto: str, clase: str) -> str:
    detalle = f"Es un poema de {len(versos(texto))} versos." if clase == "poema" else f"Es un pasaje de teatro de {len(texto.split())} palabras."
    mensaje = cliente.messages.create(
        model=MODELO,
        max_tokens=2000,   # leaves room for Sonnet's reasoning before the prompt
        system=INSTRUCCIONES,
        messages=[{"role": "user", "content": f"{detalle}\n\n{texto}"}],
    )
    encargo = texto_de(mensaje).strip()
    if comparte_palabras(encargo, texto):
        raise ValueError(f"El encargo copia el texto: {encargo[:80]}")
    return encargo


def generar(unidades: list[dict], cache: Path, cliente, hilos: int = 8) -> dict[str, str]:
    hechos: dict[str, str] = {}
    if cache.exists():
        for linea in cache.read_text().splitlines():
            r = json.loads(linea)
            if "encargo" in r:
                hechos[r["id"]] = r["encargo"]
    pendientes = [u for u in unidades if u["id"] not in hechos]
    candado = threading.Lock()

    def uno(u: dict) -> None:
        try:
            r = {"id": u["id"], "encargo": pedir_encargo(cliente, u["texto"], u["clase"])}
        except Exception as e:  # an isolated failure does not bring down the batch: it is recorded and retried on resume
            r = {"id": u["id"], "error": str(e)}
        with candado:
            with cache.open("a") as f:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            if "encargo" in r:
                hechos[r["id"]] = r["encargo"]

    with ThreadPoolExecutor(max_workers=hilos) as pool:
        list(pool.map(uno, pendientes))
    return hechos
