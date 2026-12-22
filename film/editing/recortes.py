"""Trims each take by what is said in it, not by the shot's duration in the animatic.

Usage: python recortes.py I-2   → fills in planos.json the trim, what Whisper hears and its match with the script

Seedance does not say the line at the same second as the animatic (or at the same pace): cutting the take to
the animatic's duration leaves cut-off lines or silent shots. Whisper locates the first and last word, and the
shot runs from one to the other with some air. Shots without dialogue (LTX) are left whole.
"""

import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ANTES, DESPUES, MINIMO = 0.4, 0.6, 1.5   # seconds of air before the first word and after the last; minimum shot length


def recorte(palabras: list, largo: float, dur: float = 0.0, desfase: float = 0.0) -> list | None:
    """`[desde, hasta]` of the take. It starts as long before the first word as in the animatic (`desfase`: second of the
    first line within its shot), with a minimum of air, and lasts at least as long as the animatic shot, so as not
    to lose the action, and as long as needed for the line to finish."""
    if not palabras:
        return None
    desde = max(0.0, palabras[0][0] - max(ANTES, desfase))
    hasta = min(largo, max(palabras[-1][1] + DESPUES, desde + dur, desde + MINIMO))
    desde = max(0.0, min(desde, hasta - MINIMO))
    return [round(float(desde), 2), round(float(hasta), 2)]


def _palabras(texto: str) -> list:
    return re.sub(r"[^\wáéíóúüñ ]", " ", texto.lower()).split()


def parecido(esperado: str, oido: str) -> float:
    return difflib.SequenceMatcher(None, _palabras(esperado), _palabras(oido)).ratio()


def largo_de(ruta: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                 str(ruta)], capture_output=True, text=True, check=True).stdout)


def main(cuadro: str) -> None:
    import numpy as np
    from faster_whisper import WhisperModel

    cargado = []

    def modelo():
        if not cargado:
            cargado.append(WhisperModel("large-v3", device="cpu", compute_type="int8"))
        return cargado[0]

    ruta = AQUI / cuadro / "planos.json"
    planos = json.loads(ruta.read_text(encoding="utf-8"))
    for p in planos:
        toma = AQUI / cuadro / p["elegida"]
        largo = largo_de(toma)
        if p["audio"] != "nativo":
            p.setdefault("recorte", [0.0, round(largo, 2)])      # no dialogue: whole, unless it already has a trim
            continue
        if p.get("oida") != p["elegida"]:                       # Whisper only for takes that have not been heard yet
            crudo = subprocess.run(["ffmpeg", "-v", "error", "-i", str(toma), "-vn", "-ac", "1", "-ar", "16000", "-f",
                                    "f32le", "-"], capture_output=True, check=True).stdout
            segmentos, _ = modelo().transcribe(np.frombuffer(crudo, dtype=np.float32), language="es",
                                               word_timestamps=True, vad_filter=True)
            ws = [w for s in segmentos for w in s.words]
            p["oido"] = "".join(w.word for w in ws).strip()
            p["palabras"] = [[round(float(w.start), 2), round(float(w.end), 2)] for w in ws]
            p["oida"] = p["elegida"]
        p["parecido"] = round(parecido(" ".join(r["texto"] for r in p["replicas"]), p["oido"]), 2)
        desfase = p["replicas"][0]["desde"] if p["replicas"] else 0.0
        p["recorte"] = recorte(p["palabras"], largo, p["duracion"], desfase) or [0.0, round(largo, 2)]
        aviso = "  ← REVISAR" if p["parecido"] < 0.85 else ""
        print(f"P{p['n']}: {p['recorte']} {p['parecido']:.2f} «{p['oido']}»{aviso}", flush=True)
    ruta.write_text(json.dumps(planos, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
