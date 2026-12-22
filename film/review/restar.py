"""Difference between two frames: heat map over image A and a list of the areas that change.
uv run --with pillow --with numpy --with scipy python restar.py A.png B.png salida.jpg [umbral=40] [ancho=1920] [apertura=1]
Aligns by size (not by content). Paints in red whatever differs by more than the threshold (0-255, RGB sum/3),
after a slight blur to ignore generation noise. Prints the boxes of the large areas."""
import sys, numpy as np
from PIL import Image, ImageFilter, ImageDraw
from scipy import ndimage
a, b, out = sys.argv[1], sys.argv[2], sys.argv[3]
thr = float(sys.argv[4]) if len(sys.argv) > 4 else 40
it = int(sys.argv[6]) if len(sys.argv) > 6 else 1
W = int(sys.argv[5]) if len(sys.argv) > 5 else 1920
H = round(W * 9 / 16)
A = Image.open(a).convert('RGB').resize((W, H), Image.LANCZOS)
B = Image.open(b).convert('RGB').resize((W, H), Image.LANCZOS)
fa = np.asarray(A.filter(ImageFilter.GaussianBlur(3)), float)
fb = np.asarray(B.filter(ImageFilter.GaussianBlur(3)), float)
d = np.abs(fa - fb).mean(2)
m = ndimage.binary_opening(d > thr, iterations=it)
lab, n = ndimage.label(m)
boxes = []
for i, sl in enumerate(ndimage.find_objects(lab), 1):
    area = (lab[sl] == i).sum()
    if area > W * H * 0.0003:
        boxes.append((area, sl[1].start, sl[0].start, sl[1].stop, sl[0].stop))
boxes.sort(reverse=True)
base = np.asarray(A, float) * 0.55
heat = np.clip(d * 3, 0, 255)
over = base.copy(); over[..., 0] = np.maximum(base[..., 0], heat)
img = Image.fromarray(over.astype(np.uint8)); dr = ImageDraw.Draw(img)
for _, x0, y0, x1, y1 in boxes[:12]:
    dr.rectangle([x0, y0, x1, y1], outline=(255, 255, 0), width=3)
img.save(out, quality=90)
print(f'diferencia media {d.mean():.1f}; zonas > umbral {thr}: {len(boxes)}')
for area, x0, y0, x1, y1 in boxes[:12]:
    print(f'  x {x0}-{x1}  y {y0}-{y1}  ({area/(W*H)*100:.2f} % del cuadro)')
