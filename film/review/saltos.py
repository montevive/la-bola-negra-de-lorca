"""One-frame jumps in a take: Seedance sometimes abruptly changes the look or the framing mid-take (I-2 v2, P23
and P50). Contact sheets and camera drift do not show them. A peak may also be real movement: always look at
the frames before and after.

Usage: uv run --no-project --with numpy --with opencv-python-headless python saltos.py tomas/X.mp4 [more…]
Prints, per take, the median difference between consecutive frames and the peaks (second, difference).
Reference: P23 gave 14.1 with median 1.22 and P50 12.8 with median 1.07; a clean shot stays under 2.5.
"""
import sys

import cv2
import numpy as np


def picos(ruta):
    c = cv2.VideoCapture(ruta)
    fps = c.get(cv2.CAP_PROP_FPS) or 24
    prev, d = None, []
    while True:
        ok, f = c.read()
        if not ok:
            break
        g = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (320, 180)).astype(float)
        if prev is not None:
            d.append(np.abs(g - prev).mean())
        prev = g
    d = np.array(d)
    m = float(np.median(d)) if len(d) else 0.0
    return m, [(round((i + 1) / fps, 2), round(float(v), 1)) for i, v in enumerate(d) if v > max(4 * m, 2.5)]


for ruta in sys.argv[1:]:
    m, p = picos(ruta)
    print(ruta.split("/")[-1], "mediana", round(m, 2), p)
