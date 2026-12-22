"""Labeled copy of a 1080p edit (shot, take or cut, camera and timecode at the top left) and the table of its
shots with their times in the edit, for reviewing and noting faults.

Usage:
  python rotular_1080.py <cuadro> <video_1080.mp4> <salida.mp4> <tabla.json>
      scenes edited with montar.py from planos.json (I-1, I-2, III-2)
  python rotular_1080.py <cuadro> <video_1080.mp4> <salida.mp4> <tabla.json> <montaje_480.mp4> <lista_cortes.txt>
      scenes made of cuts with montar_1080.py (I-3, II, III-1): the segments come from assigning each frame of
      the 480p edit to its cut. Shots with no cut of their own go inside the previous cut («P1–P3»).
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from montar import AQUI, cargar, linea_de_tiempo
from rotular import MARGEN, _pintar, lista

FPS = 24


def minuto(t: float) -> str:
    return f"{int(t // 60)}:{t % 60:04.1f}"


def tramos_planos(cuadro: str) -> list:
    out = []
    for p in linea_de_tiempo(cargar(AQUI / cuadro / "planos.json")):
        if p.get("fuera"):
            continue
        out.append({"planos": [p["n"]], "desde": p["nuevo_inicio"], "hasta": round(p["nuevo_inicio"] + p["dur"], 3),
                    "toma": Path(p["elegida"]).stem.replace("-seedvr2", ""), "camara": p["camara"]})
    return out


def planos_por_corte(planos: list) -> dict:
    """cut (path) → shots it covers: its own and the following ones without a cut (except removed ones)."""
    out, actual = {}, None
    for p in planos:
        if p.get("corte"):
            actual = p["corte"]
            out.setdefault(actual, []).append(p["n"])
        elif actual and p.get("estado") != "suprimido" and not p.get("fuera"):
            out[actual].append(p["n"])
    return out


def tramos_cortes(cuadro: str, montaje: str, lista_cortes: str) -> list:
    from montar_1080 import asignar, miniaturas
    planos = json.load(open(AQUI / cuadro / "planos.json"))
    camara = {p["n"]: p["camara"] for p in planos}
    cubre = planos_por_corte(planos)
    cortes = [l.strip() for l in open(lista_cortes) if l.strip()]
    asig = asignar(miniaturas(montaje), [miniaturas(AQUI / cuadro / c) for c in cortes])
    out, t = [], 0
    for n, c in enumerate(cortes):
        k = sum(1 for a in asig if a[0] == n)
        ns = cubre.get(c) or [int(re.search(r"P(\d+)", Path(c).stem).group(1))]   # inserts: the shot in the file name
        out.append({"planos": ns, "desde": round(t / FPS, 3), "hasta": round((t + k) / FPS, 3), "toma": Path(c).stem,
                    "camara": camara.get(ns[0], "") if c in cubre else "inserto"})
        t += k
    return out


def texto(tr: dict) -> str:
    ns = tr["planos"]
    p = f"P{ns[0]}" if len(ns) == 1 else f"P{ns[0]}–P{ns[-1]}"
    return f"{p} · {tr['toma']} · {tr['camara']} · {minuto(tr['desde'])}"


def rotular(video: str, trs: list, salida: str) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        etiquetas = []
        for i, tr in enumerate(trs):
            _pintar(texto(tr), Path(tmp) / f"{i:02d}.png")
            etiquetas.append({"n": i, "desde": tr["desde"], "hasta": tr["hasta"]})
        (Path(tmp) / "lista.txt").write_text(lista(etiquetas, Path(tmp)))
        pista = Path(tmp) / "rotulos.mov"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(Path(tmp) / "lista.txt"),
                        "-vf", f"fps={FPS},format=rgba", "-c:v", "qtrle", str(pista)], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-i", str(pista), "-filter_complex",
                        f"[0:v][1:v]overlay={MARGEN}:{MARGEN}:eof_action=pass[v]", "-map", "[v]", "-map", "0:a",
                        "-c:v", "libx264", "-crf", "18", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "copy",
                        salida], check=True)


if __name__ == "__main__":
    cuadro, video, salida, tabla = sys.argv[1:5]
    trs = tramos_cortes(cuadro, *sys.argv[5:7]) if len(sys.argv) > 5 else tramos_planos(cuadro)
    Path(tabla).write_text(json.dumps({"cuadro": cuadro, "video": Path(salida).name, "tramos": trs}, ensure_ascii=False,
                                      indent=1))
    rotular(video, trs, salida)
    print(f"{salida}: {len(trs)} rótulos, {trs[-1]['hasta']:.2f} s")
