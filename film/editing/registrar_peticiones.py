"""Recovers from the Claude Code session log every Higgsfield request (video and image) with its job_id and saves
it to <cuadro>/peticiones-higgsfield.json: prompt, duration, references. Without this, prompts stay only
in the log.

Usage: python registrar_peticiones.py I-2 ~/.claude/projects/<proyecto>/<sesión>.jsonl [from YYYY-MM-DD]
Keeps what was already recorded and adds what is new (by job_id).
"""

import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent


def peticiones(log: Path, desde: str) -> list:
    usos, resultados = {}, {}
    for linea in log.open(encoding="utf-8"):
        try:
            d = json.loads(linea)
        except json.JSONDecodeError:
            continue
        contenido = d.get("message", {}).get("content")
        if not isinstance(contenido, list):
            continue
        for c in contenido:
            if c.get("type") == "tool_use" and c.get("name", "").endswith(("generate_video_batch", "generate_image_batch", "generate_video", "generate_image")):
                usos[c["id"]] = (d.get("timestamp") or "", c["name"].split("__")[-1], c["input"])
            if c.get("type") == "tool_result" and c.get("tool_use_id") in usos:
                t = c["content"] if isinstance(c["content"], str) else "".join(
                    x.get("text", "") for x in c["content"] if isinstance(x, dict))
                resultados[c["tool_use_id"]] = t
    salida = []
    for k, (fecha, herramienta, entrada) in usos.items():
        try:
            jobs = {j.get("index"): j.get("job_id") for j in json.loads(resultados.get(k, "{}")).get("jobs", [])}
        except json.JSONDecodeError:
            jobs = {}
        if "params" in entrada:  # single generate_video / generate_image calls: {"results": [{"id": …}]}
            try:
                ids = [x.get("id") for x in json.loads(resultados.get(k, "{}")).get("results", [])]
            except json.JSONDecodeError:
                ids = []
            if ids and ids[0] and fecha >= desde and not entrada["params"].get("get_cost"):
                salida.append({"job_id": ids[0], "fecha": fecha, "herramienta": herramienta, "indice": 0,
                               "params": entrada["params"]})
        for r in entrada.get("requests", []):
            if jobs.get(r.get("index")) and fecha >= desde:
                salida.append({"job_id": jobs[r["index"]], "fecha": fecha, "herramienta": herramienta,
                               "indice": r["index"], "params": r["params"]})
    return salida


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    ruta = AQUI / sys.argv[1] / "peticiones-higgsfield.json"
    viejas = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else []
    vistas = {p["job_id"] for p in viejas}
    nuevas = [p for p in peticiones(Path(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else "") if p["job_id"] not in vistas]
    ruta.write_text(json.dumps(viejas + nuevas, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(nuevas)} peticiones nuevas; {len(viejas) + len(nuevas)} en total")
