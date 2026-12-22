"""Face similarity (ArcFace, InsightFace buffalo_l) of each frame against the character sheets.
Output: identidad.json with, per frame, the detected faces (box, size) and their cosine against each sheet."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from insightface.app import FaceAnalysis

H = Path(sys.argv[1])          # character sheet folder
carpetas = [Path(c) for c in sys.argv[2:]]
app = FaceAnalysis(name="buffalo_l", providers=["CUDAExecutionProvider", "CPUExecutionProvider"])
app.prepare(ctx_id=-1, det_size=(1024, 1024))


def caras(img):
    return sorted(app.get(img), key=lambda f: -(f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))


hojas = {}
for nombre in sorted(p.stem for p in H.glob("*.jpg")):
    img = cv2.imread(str(H / f"{nombre}.jpg"))
    fs = caras(img)
    # the sheet has several views: mean of the embeddings of the large faces (≥ 60% of the largest)
    big = [f for f in fs if (f.bbox[2] - f.bbox[0]) >= 0.6 * (fs[0].bbox[2] - fs[0].bbox[0])]
    e = np.mean([f.normed_embedding for f in big], 0)
    hojas[nombre] = e / np.linalg.norm(e)
    print(nombre, "caras", len(fs), "usadas", len(big))

out = {}
for c in carpetas:
    for f in sorted(c.glob("*.jpg")):
        img = cv2.imread(str(f))
        r = []
        for fc in caras(img)[:4]:
            w = int(fc.bbox[2] - fc.bbox[0])
            r.append({"caja": [int(v) for v in fc.bbox], "ancho": w, "det": round(float(fc.det_score), 2),
                      "sim": {k: round(float(fc.normed_embedding @ v), 3) for k, v in hojas.items()},
                      "emb": [round(float(x), 5) for x in fc.normed_embedding]})
        out[f"{c.name}/{f.name}"] = r
Path("identidad.json").write_text(json.dumps(out))
np.savez("hojas.npz", **hojas)
print("fotogramas", len(out))
