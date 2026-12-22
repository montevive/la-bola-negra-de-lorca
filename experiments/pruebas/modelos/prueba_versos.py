"""Verse test for models with an OpenAI-compatible API (llama.cpp): four prompts, two seeds.

Usage:
  uv run python pruebas/modelos/prueba_versos.py --modelo qwen-3.8-27b --sin-razonar --salida resultados/x.json
Without --url, the server is http://LORCA_SERVIDOR:8080 (127.0.0.1 if the variable is unset).
With --con-modelos N, each prompt is preceded by the N most similar Lorca poems (modelos_lorca.py, which reads
LORCA_DATOS/entrenamiento/unidades.jsonl); the ballad prompt with an example already carries
its own, luna.txt: Lorca's «Romance de la luna, luna», which you have to place next to this file.
"""

import argparse
import json
import os
import time
import urllib.request
from pathlib import Path

from metrica import romance, versos
from modelos_lorca import Biblioteca, con_modelos

AQUI = Path(__file__).parent
SISTEMA = ("Eres Federico García Lorca en el verano de 1936, en la Huerta de San Vicente. Escribes versos tuyos, con tu voz: "
           "imágenes concretas de la Vega, de Granada y de la casa, metáforas sorprendentes, nada de explicaciones. "
           "Devuelve solo el poema, con su título, sin comentarios.")
LUNA = AQUI / "luna.txt"
TAREAS = {
    "romance": (0.8, "Escribe un romance de 16 versos octosílabos, con asonancia á-a en los versos pares, sobre el aguador que sube por el camino de la Vega a mediodía de julio y no le compra nadie."),
    "romance_con_modelo": (0.6, ("Este es un romance tuyo, para que tengas el oído en tu metro (octosílabos, asonancia á-o en los pares):\n\nRomance de la luna, luna\n\n{luna}\n\n"
                                "Ahora escribe un romance nuevo, de 16 versos octosílabos con asonancia á-a en los pares, sobre el aguador que sube por el camino de la Vega a mediodía de julio y no le compra nadie.")),
    "cancion": (0.8, "Escribe una canción breve, como las de tu libro Canciones, de versos cortos y con un estribillo, sobre el agua de la alberca que amanece helada en enero."),
    "copla": (0.8, "Escribe la copla que canta la criada mientras friega en una casa burguesa de Granada, el día en que al señorito le han echado bola negra en el Casino. Que no lo nombre: 8 versos, con aire de copla popular andaluza."),
}


def pedir(url: str, modelo: str, tarea: str, semilla: int, max_tokens: int, sin_razonar: bool, biblioteca=None, n_modelos: int = 0) -> dict:
    temperatura, encargo = TAREAS[tarea]
    if tarea == "romance_con_modelo":
        encargo = encargo.replace("{luna}", LUNA.read_text("utf-8"))
    elegidos = biblioteca.elegir(encargo, n_modelos) if biblioteca and tarea != "romance_con_modelo" else []
    if elegidos:
        encargo = con_modelos(encargo, elegidos)
    cuerpo = {"model": modelo, "temperature": temperatura, "top_p": 0.95, "max_tokens": max_tokens, "seed": semilla,
              "messages": [{"role": "system", "content": SISTEMA}, {"role": "user", "content": encargo}]}
    if sin_razonar:
        cuerpo["chat_template_kwargs"] = {"enable_thinking": False}
    t = time.time()
    peticion = urllib.request.Request(f"{url}/v1/chat/completions", json.dumps(cuerpo).encode(), {"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(peticion, timeout=900))
    mensaje = r["choices"][0]["message"]
    texto = mensaje.get("content") or ""
    medida = romance(texto, "a-a") if tarea.startswith("romance") else {"versos": len(versos(texto))}
    if tarea == "copla":
        medida["nombra"] = [w for w in ("bola", "negra", "casino") if w in texto.lower()]
    return {"modelo": modelo, "tarea": tarea, "semilla": semilla, "modelos": [p["id"] for p in elegidos], "texto": texto, "razonamiento_chars": len(mensaje.get("reasoning_content") or ""),
            "segundos": round(time.time() - t, 1), "tokens": r["usage"]["completion_tokens"], **medida}


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--url", default=f"http://{os.environ.get('LORCA_SERVIDOR') or '127.0.0.1'}:8080")
    a.add_argument("--modelo", required=True)
    a.add_argument("--max-tokens", type=int, default=1500)
    a.add_argument("--sin-razonar", action="store_true")
    a.add_argument("--salida", required=True)
    a.add_argument("--con-modelos", type=int, default=0, help="Lorca poems placed as examples before each prompt")
    args = a.parse_args()
    if not LUNA.is_file():
        a.error(f"falta {LUNA}: el «Romance de la luna, luna», un verso por línea")
    biblioteca = None
    if args.con_modelos:
        unidades = Path(os.environ.get("LORCA_DATOS", AQUI.parent.parent)) / "entrenamiento" / "unidades.jsonl"
        biblioteca = Biblioteca([u for u in map(json.loads, unidades.read_text().splitlines()) if u["clase"] == "poema"])
    resultados = [pedir(args.url, args.modelo, tarea, semilla, args.max_tokens, args.sin_razonar, biblioteca, args.con_modelos)
                  for semilla in (1, 2) for tarea in TAREAS]
    Path(args.salida).write_text(json.dumps(resultados, ensure_ascii=False, indent=1))
    for r in resultados:
        print(r["tarea"], r["semilla"], f"{r['tokens']} tok {r['segundos']} s", {k: r[k] for k in ("versos", "octosilabos", "pares_asonantes", "pares", "nombra") if k in r})
