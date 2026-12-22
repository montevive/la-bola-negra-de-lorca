"""Cutaway with a slow, jump-free zoom, from a still frame or from a locked-off video.

ffmpeg's zoompan rounds the window to whole pixels on every frame, so the zoom advances in jerks; here each
frame comes from an affine transform with subpixel precision (OpenCV, Lanczos), and the zoom grows equally at
every step.

Usage:
  uv run --with numpy --with opencv-python-headless python zoom_lento.py <imagen|video> <salida.mp4> <segundos> [zoom=0.07]
      with a video, <segundos> is ignored (pass 0): the output has all its frames.
"""
import subprocess
import sys

import cv2
import numpy as np

FPS = 24
ANCHO, ALTO = 1920, 1080


def matriz(i: int, n: int, w: int, h: int, sw: int, sh: int, zoom: float) -> np.ndarray:
    """2×3 affine of frame i of n: covers the output, centered, and zooms in linearly up to 1+zoom."""
    s = max(sw / w, sh / h) * (1 + zoom * i / n)
    return np.array([[s, 0, sw / 2 - s * w / 2], [0, s, sh / 2 - s * h / 2]])


def fotogramas(entrada: str, segundos: float):
    """(number of frames, iterator): the image repeated, or the frames of the video."""
    img = cv2.imread(entrada)
    if img is not None:
        n = round(segundos * FPS)
        return n, (img for _ in range(n))
    cap = cv2.VideoCapture(entrada)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    def leer():
        while (r := cap.read())[0]:
            yield r[1]
        cap.release()
    return n, leer()


def main(entrada: str, salida: str, segundos: float, zoom: float = 0.07) -> None:
    n, fs = fotogramas(entrada, segundos)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{ANCHO}x{ALTO}",
                           "-r", str(FPS), "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                           "-map", "0:v", "-map", "1:a", "-shortest", "-c:v", "libx264", "-crf", "16", "-preset", "slow",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", salida], stdin=subprocess.PIPE)
    for i, img in enumerate(fs):
        h, w = img.shape[:2]
        ff.stdin.write(cv2.warpAffine(img, matriz(i, n - 1, w, h, ANCHO, ALTO, zoom), (ANCHO, ALTO),
                                      flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT).tobytes())
    ff.stdin.close()
    ff.wait()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]), *(float(a) for a in sys.argv[4:5]))
