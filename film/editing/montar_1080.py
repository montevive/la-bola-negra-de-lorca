"""Edits at 1080p a scene made of cuts by copying, frame by frame, the timeline of its approved 480p edit (with
the frames that edit repeats), so that the new soundtrack, made over that edit, stays in sync.

Usage: python montar_1080.py <cuadro> <montaje_480.mp4> <lista_cortes.txt> <banda.wav> <salida.mp4>
  lista_cortes.txt: paths of the cuts (relative to the <cuadro>/ folder) in edit order; for each one
  <corte>-seedvr2.mp4 is used. Each frame of the edit is assigned to a frame of a cut by comparing grayscale
  thumbnails (advance, repeat of the previous one, or first frame of the next cut); within each cut it is
  aligned again, with the upscaled version, with no jumps, keeping any repeats the edit has in the middle,
  and the edit is built from that list.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
W, H = 64, 36


def miniaturas(f):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-vf", f"scale={W}:{H},format=gray", "-f", "rawvideo",
                          "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)


def tramos(ks, total):
    """Frames ks of a cut (in the 480p edit) → consecutive [start, end) segments of the upscaled version, which has
    total frames: a repeat opens a new segment, and anything past the end repeats the last frame."""
    out = []
    for k in (min(k, total - 1) for k in ks):
        if out and k == out[-1][1]:
            out[-1] = (out[-1][0], k + 1)
        else:
            out.append((k, k + 1))
    return out


def alinear_corte(m, c, castigo=20.0):
    """Frames m of the edit taken up by a cut c → the frame of c that each one shows. The cut advances one by one
    from the start; repeating a frame in the middle costs a penalty (to avoid seeing repeats in static shots), and
    repeating the last one is free (extra frames at the end of the cut)."""
    T, K = len(m), len(c)
    coste = np.full((T, K), np.inf)
    vino = np.zeros((T, K), np.int8)  # 1: advanced, 0: repeated
    coste[0, 0] = float(np.mean((c[0] - m[0]) ** 2))
    for t in range(1, T):
        d = np.mean((c - m[t]) ** 2, axis=(1, 2))
        quedarse = coste[t - 1] + castigo
        quedarse[-1] -= castigo
        avanzar = np.r_[np.inf, coste[t - 1, :-1]]
        vino[t] = avanzar < quedarse
        coste[t] = np.minimum(avanzar, quedarse) + d
    k = int(np.argmin(coste[-1]))
    ks = [k]
    for t in range(T - 1, 0, -1):
        k -= int(vino[t, k])
        ks.append(k)
    return ks[::-1]


def asignar(M, C):
    asig = []  # (cut, frame) for each frame of the edit
    i, k = 0, -1
    for m in M:
        cand = []
        if k + 1 < len(C[i]):
            cand.append((i, k + 1))
        if k >= 0:
            cand.append((i, k))
        if i + 1 < len(C):
            cand.append((i + 1, 0))
        i, k = min(cand, key=lambda c: float(np.mean((C[c[0]][c[1]] - m) ** 2)))
        asig.append((i, k))
    return asig


def main(cuadro, montaje, lista, banda, salida):
    cortes = [l.strip() for l in open(lista) if l.strip()]
    M = miniaturas(montaje)
    C = [miniaturas(AQUI / cuadro / c) for c in cortes]
    asig = asignar(M, C)
    huecos = [n for n in range(len(C)) if not any(a[0] == n for a in asig)]
    if huecos:
        raise SystemExit(f"cortes sin asignar: {[cortes[n] for n in huecos]}")
    args, filtros, repes = [], [], 0
    for n, c in enumerate(cortes):
        up = AQUI / cuadro / c.replace(".mp4", "-seedvr2.mp4")
        # from the greedy assignment only the cut of each frame is valid: within a cut, in static shots, it confuses
        # advancing with repeating. Alignment uses the upscaled version and not the 480p one, because the decoded 480p
        # cut sometimes has one extra frame at the start
        U = miniaturas(up)
        ks = alinear_corte(M[[t for t, a in enumerate(asig) if a[0] == n]], U)
        tr = tramos(ks, len(U))
        repes += len(ks) - len(set(ks))
        args += ["-i", str(up)]
        filtros.append(f"[{n}:v]scale=1920:1080:flags=lanczos,setsar=1,fps=24,split={len(tr)}"
                       + "".join(f"[s{n}_{j}]" for j in range(len(tr))))
        for j, (a, b) in enumerate(tr):
            filtros.append(f"[s{n}_{j}]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[t{n}_{j}]")
        filtros.append("".join(f"[t{n}_{j}]" for j in range(len(tr))) + f"concat=n={len(tr)}:v=1:a=0[v{n}]")
    filtros.append("".join(f"[v{n}]" for n in range(len(C))) + f"concat=n={len(C)}:v=1:a=0[v]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args, "-i", banda, "-filter_complex", ";".join(filtros), "-map",
                    "[v]", "-map", f"{len(C)}:a", "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt",
                    "yuv420p", "-c:a", "aac", "-b:a", "256k", "-shortest", salida], check=True)
    print(f"{salida}: {len(M)} fotogramas, {len(C)} cortes, {repes} fotogramas repetidos")


if __name__ == "__main__":
    main(*sys.argv[1:6])
