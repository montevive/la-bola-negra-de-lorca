"""Edits at 1080p a scene made of cuts (I-3, II, III-1): the cuts of planos.json in order, each in its version
upscaled with SeedVR2 (<corte>-seedvr2.mp4) and, if missing, the 480p cut scaled with lanczos (with a warning).
The sound is that of the cut as our cutting scripts, not published, left it (not all of them level the volume), padded to the duration of its
video. Only the `corte` of each shot goes in: if it has more in `cortes`, the others are left out.

Usage: python montar_cortes.py I-3 → I-3/I-3-1080.mp4
"""
import json
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
cuadro = sys.argv[1]
d = json.loads((AQUI / cuadro / "planos.json").read_text())
planos = d["planos"] if isinstance(d, dict) else d
cortes = []
for p in planos:
    c = p.get("corte")
    if c and not p.get("suprimido") and c not in cortes:
        cortes.append(c)
args, filtros, faltan = [], [], []
for i, c in enumerate(cortes):
    up = AQUI / cuadro / c.replace(".mp4", "-seedvr2.mp4")
    orig = AQUI / cuadro / c
    if not up.exists():
        faltan.append(c)
    args += ["-i", str(up if up.exists() else orig), "-i", str(orig)]
    dv = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration",
                               "-of", "csv=p=0", str(orig)], capture_output=True, text=True).stdout)
    filtros.append(f"[{2*i}:v]scale=1920:1080:flags=lanczos,fps=24,setsar=1,trim=0:{dv:.4f},setpts=PTS-STARTPTS[v{i}]")
    filtros.append(f"[{2*i+1}:a]apad,atrim=0:{dv:.4f},asetpts=PTS-STARTPTS[a{i}]")
filtros.append("".join(f"[v{i}][a{i}]" for i in range(len(cortes))) + f"concat=n={len(cortes)}:v=1:a=1[v][a]")
salida = AQUI / cuadro / f"{cuadro}-1080.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", *args, "-filter_complex", ";".join(filtros), "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                str(salida)], check=True)
print(salida.name, len(cortes), "cortes;", f"sin escalar: {', '.join(faltan)}" if faltan else "todos escalados")
