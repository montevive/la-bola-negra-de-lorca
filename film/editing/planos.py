"""Production record of a scene: one shot per cut of the animatic, with its frame, its prompt and its takes.

Usage: python planos.py nuevo III-2   (creates III-2/planos.json from the animatic timeline; never overwrites one)
"""

import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ANIMATICA = AQUI.parent / "animatic"            # the name in the published copy
if not ANIMATICA.is_dir():
    ANIMATICA = AQUI.parent / "animatica"


def nuevo(cal: dict) -> list:
    planos = []
    for p in cal["planos"]:
        reps = [{"personaje": r["personaje"], "texto": r["texto"], "desde": round(r["inicio"] - p["inicio"], 3)}
                for r in cal["replicas"] if p["inicio"] <= r["inicio"] < p["fin"] and not r["off"]]
        planos.append({"n": p["n"], "camara": p["camara"], "inicio": round(p["inicio"], 3),
                       "duracion": round(p["fin"] - p["inicio"], 3), "replicas": reps,
                       "audio": "nativo" if reps else "ninguno", "fotograma": None, "prompt": "", "tomas": [],
                       "elegida": None})
    return planos


def escribir(ruta: Path, planos: list) -> None:
    if ruta.exists():
        raise SystemExit(f"{ruta} ya existe: no se pisa (puede tener tomas elegidas)")
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(planos, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "nuevo":
        raise SystemExit(__doc__)
    cuadro = sys.argv[2]
    cal = json.loads((ANIMATICA / "salida" / cuadro / "calendario.json").read_text(encoding="utf-8"))
    escribir(AQUI / cuadro / "planos.json", nuevo(cal))
    print(AQUI / cuadro / "planos.json")
