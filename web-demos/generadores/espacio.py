# /// script
# dependencies = ["numpy", "pillow"]
# ///
"""Where is Carlos?: two frames of a scene and the space that VGGT rebuilds from them.

Leaves in the destination the two frames (1.webp and 2.webp, with the provenance mark), nube.bin (60,000 points;
the format is in espacio.mjs) and datos.json: where VGGT puts each character, how far each one moves from one
frame to the other, before and after the second one was made again, the two cameras, and the table and the walls
to draw the floor plan.

It reads what film/review/vggt_run.py wrote. Everything ends up in meters, with the camera of the first frame at
the origin: on the floor plan, x to the right and y toward the back; in the cloud, y is the height and the back
is negative z, as in three.js. The scale comes from assuming that the camera is 1.5 m above the floor.

Needs node, for the mark.
"""

import json
from pathlib import Path

import numpy as np
from PIL import Image

import procedencia

VGGT = Path("research_notes/taller-pelicula/vggt")
# The two frames, and the model that made each one.
FOTOS = [("vg-general", "Nano Banana Pro"), ("vg-p51full", "Seedance 2.5")]
QUIENES = ["Carlos", "Lorenzo"]  # Not Enrique: his mark in the first frame fell on the wall, above his head
ANCHO, ALTO, CALIDAD = 846, 476, 80
RECORTE = (4 / 854, 0, 850 / 854, 476 / 480)      # without the bottom 4 px of a 480-pixel frame, and as many at the sides
PUNTOS = 60_000
MESA = [[-0.95, 4.0], [0.4, 4.0], [0.4, 5.2], [-0.95, 5.2]]    # by eye, over the points of its front and its top


def leer_ply(ruta: Path) -> np.ndarray:
    datos = ruta.read_bytes()
    return np.frombuffer(datos[datos.index(b"end_header\n") + 11:], dtype=[("p", "<f4", 3), ("c", "u1", 3)])


def guardar_foto(ruta: Path, destino: Path, texto: str) -> None:
    imagen = Image.open(ruta).convert("RGB")
    caja = [v * lado for v, lado in zip(RECORTE, imagen.size * 2)]
    imagen.resize((ANCHO, ALTO), Image.LANCZOS, box=caja).save(destino, "WEBP", quality=CALIDAD, method=6, xmp=procedencia.xmp(texto))


def pared(x: np.ndarray, y: np.ndarray) -> list[float]:
    """The line x = a + b·y that best goes through those points."""
    b, a = np.polyfit(y, x, 1)
    return [round(float(a), 3), round(float(b), 3)]


def generar(fuentes: Path, destino: Path, puertas: dict) -> None:
    carpeta = fuentes / VGGT / "C-carlos"
    informe = json.loads((carpeta / "report.json").read_text(encoding="utf-8"))
    arreglado = json.loads((fuentes / VGGT / "C-fix/report.json").read_text(encoding="utf-8"))
    metros, camaras = informe["approx_m_per_unit"], informe["cameras"]

    for n, (nombre, modelo) in enumerate(FOTOS, 1):
        guardar_foto(fuentes / VGGT / "in" / f"{nombre}.png", destino / f"{n}.webp", procedencia.marca("espacio", modelo))

    # The cloud, from the axes of the first camera to those of the floor plan
    color, origen = leer_ply(carpeta / "cloud_rgb.ply"), leer_ply(carpeta / "cloud_src.ply")
    if not np.array_equal(color["p"], origen["p"]):
        raise ValueError("las dos nubes no llevan los mismos puntos")
    ejes, arriba = informe["plan_axes_world"], np.array(informe["floor_normal_world"])
    p = color["p"].astype(float)
    x, y = p @ np.array(ejes["x"]) * metros, p @ np.array(ejes["y"]) * metros
    alto = (camaras[0]["height_above_floor"] + p @ arriba) * metros
    paredes = [pared(x[s], y[s]) for s in ((x < -1.9) & (alto > 1.2), (x > 1.3) & (y > 5) & (alto > 2))]

    elegidos = np.random.default_rng(0).choice(len(p), PUNTOS, replace=False)
    elegidos = elegidos[np.argsort(alto[elegidos], kind="stable")]          # from bottom to top: that way the ceiling can be left undrawn
    nube = np.stack([x, alto, -y], axis=1)[elegidos]
    minimo, maximo = np.floor(nube.min(0) * 100) / 100, np.ceil(nube.max(0) * 100) / 100
    enteros = np.round((nube - minimo) / (maximo - minimo) * 65535).astype("<u2")
    segundo = origen["c"][elegidos]                        # blue, the first frame; red, the second
    (destino / "nube.bin").write_bytes(enteros.tobytes() + color["c"][elegidos].tobytes()
                                       + (segundo[:, 0] > segundo[:, 2]).astype("u1").tobytes())

    # The marks: where they are on the floor plan and in their frame, as a fraction of its size
    orden, (alto_px, ancho_px) = [f for f, _ in FOTOS], informe["processed_size_hw"]
    marcas = []
    for m in informe["marks"]:
        if m["label"] not in QUIENES:
            continue
        u, v = m["pixel"][0] / ancho_px, m["pixel"][1] / alto_px
        marcas.append({"quien": m["label"], "foto": orden.index(m["image"]),
                       "en": [round(c * metros, 3) for c in m["plan_xy"]], "alto": round(m["height_above_floor"] * metros, 3),
                       "pixel": [round((u - RECORTE[0]) / (RECORTE[2] - RECORTE[0]), 4), round(v / RECORTE[3], 4)]})

    def distancias(informe: dict) -> dict:
        return {q: informe["consistency"]["mark_spread"][q]["max_plan_dist_approx_m"] for q in QUIENES}
    datos = {
        "antes": distancias(informe), "despues": distancias(arreglado), "marcas": marcas,
        "camaras": [{"en": [round(c * metros, 3) for c in k["plan_xy"]], "giro": k["yaw_deg_in_plan"], "campo": k["hfov_deg"]} for k in camaras],
        "mesa": MESA, "paredes": paredes,
        "nube": {"puntos": PUNTOS, "min": minimo.round(2).tolist(), "max": maximo.round(2).tolist()},
    }
    (destino / "datos.json").write_text(json.dumps(datos, separators=(",", ":")), encoding="utf-8")
    print(f"espacio: antes {datos['antes']}, después {datos['despues']}; {PUNTOS} puntos de {len(p)}; paredes {paredes}")
