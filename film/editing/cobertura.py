"""Coverage editing: several cameras that each shoot the whole of the same stretch, with the same voice reference.

Each long take says the same lines as the animatic, but not at the same second. The anchors locate each
animatic line in the take (using the words Whisper hears), and mapear maps any instant of the animatic to
the take, interpolating between anchors. So each shot is cut from its camera's take at the right moment.
"""

from pathlib import Path

from recortes import _palabras

AQUI = Path(__file__).resolve().parent
ANIMATICA = AQUI.parent / "animatic"            # the name in the published copy
if not ANIMATICA.is_dir():
    ANIMATICA = AQUI.parent / "animatica"

AIRE = 0.3   # seconds before the line a shot opens with


def anclas(lineas: list, palabras: list) -> list:
    """lineas: [(second in the animatic, text)]; palabras: [(word, start in the take)] in order.
    Returns [(second in the animatic, second in the take)] for the lines found, in order."""
    oidas = [(_palabras(p)[0] if _palabras(p) else "", t) for p, t in palabras]
    salida, desde = [], 0
    for t_ref, texto in lineas:
        buscar = _palabras(texto)[:2]
        for i in range(desde, len(oidas) - len(buscar) + 1):
            if [w for w, _ in oidas[i:i + len(buscar)]] == buscar:
                salida.append((t_ref, oidas[i][1]))
                desde = i + len(buscar)
                break
    return salida


def arranque(t: float, fines_de_silencio: list) -> float:
    """Whisper sometimes places a word late: if a silence ends shortly before it, the sound starts there."""
    antes = [f for f in fines_de_silencio if t - 0.5 <= f <= t + 0.05]
    return max(antes) if antes else t


def silencios(ruta) -> list:
    """Seconds at which each silence in the take ends (ffmpeg silencedetect)."""
    import re
    import subprocess
    salida = subprocess.run(["ffmpeg", "-i", str(ruta), "-af", "silencedetect=n=-35dB:d=0.15", "-f", "null", "-"],
                            capture_output=True, text=True).stderr
    return [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", salida)]


def mapear(t: float, a: list) -> float:
    """Animatic second → take second: linear between anchors; outside them, at the same rate."""
    if t <= a[0][0]:
        return a[0][1] + (t - a[0][0])
    if t >= a[-1][0]:
        return a[-1][1] + (t - a[-1][0])
    for (r0, k0), (r1, k1) in zip(a, a[1:]):
        if r0 <= t <= r1:
            return k0 + (t - r0) * (k1 - k0) / (r1 - r0)
    raise ValueError(t)


def corte_frase(texto: str, palabras: list, largo: float, antes: float = 0.4, despues: float = 0.5,
                minimo: float = 1.5, desde_t: float = 0.0) -> list | None:
    """`[desde, hasta]` (from, to) of a single line in a take that says several: palabras is [(word, start, end)].
    With some air before and after, without overlapping the next or previous line; None if not found."""
    buscar = _palabras(texto)
    oidas = [(_palabras(p)[0] if _palabras(p) else "", i, f) for p, i, f in palabras]
    clave = buscar[:2]
    for k in range(len(oidas) - len(clave) + 1):
        if oidas[k][1] < desde_t:
            continue
        if [w for w, _, _ in oidas[k:k + len(clave)]] == clave:
            j = min(k + len(buscar) - 1, len(oidas) - 1)
            desde = oidas[k][1] - antes
            if k > 0:
                desde = max(desde, (oidas[k - 1][2] + oidas[k][1]) / 2)     # do not include the end of the previous one
            hasta = oidas[j][2] + despues
            if j + 1 < len(oidas):
                hasta = min(hasta, (oidas[j][2] + oidas[j + 1][1]) / 2)     # nor the start of the next one
            hasta = max(hasta, min(largo, desde + minimo)) if j + 1 >= len(oidas) else hasta
            return [round(max(0.0, desde), 2), round(min(largo, hasta), 2)]
    return None


def cortes(cal: dict, tramo: tuple, camaras: dict, palabras: dict, fines: dict | None = None) -> dict:
    """Trim of each shot of the stretch [a, b] within its camera's long take.

    camaras: {camera: take}; palabras: {take: [(word, start)]} from Whisper. Returns {n: `(take, [desde, hasta])`}."""
    planos = {p["n"]: p for p in cal["planos"]}
    origen, fin = planos[tramo[0]]["inicio"], planos[tramo[1]]["fin"]
    lineas = [(r["inicio"] - origen, r["texto"]) for r in cal["replicas"]
              if origen - 0.05 <= r["inicio"] < fin - 0.05 and not r.get("off")]
    salida = {}
    for n in range(tramo[0], tramo[1] + 1):
        toma = camaras[planos[n]["camara"]]
        a = anclas(lineas, palabras[toma])
        if not a:
            raise SystemExit(f"P{n}: Whisper no encuentra ninguna frase del tramo en {toma}")
        desde = mapear(planos[n]["inicio"] - origen, a)
        if any(abs(t - (planos[n]["inicio"] - origen)) < 0.1 for t, _ in lineas):
            # the shot opens with a line: do not clip its first syllable
            desde = (arranque(desde, fines[toma]) if fines else desde) - AIRE
        salida[n] = (toma, [round(max(0.0, desde), 2), round(mapear(planos[n]["fin"] - origen, a), 2)])
    return salida


def oir(ruta) -> list:
    """[(word, start)] of a take, with Whisper."""
    import subprocess

    import numpy as np
    from faster_whisper import WhisperModel

    crudo = subprocess.run(["ffmpeg", "-v", "error", "-i", str(ruta), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                           capture_output=True, check=True).stdout
    segmentos, _ = WhisperModel("large-v3", device="cpu", compute_type="int8").transcribe(
        np.frombuffer(crudo, dtype=np.float32), language="es", word_timestamps=True, vad_filter=True)
    return [(w.word, round(float(w.start), 2)) for s in segmentos for w in s.words]


def oir_con_fin(ruta) -> list:
    """[(word, start, end)] of a take, with Whisper."""
    import subprocess

    import numpy as np
    from faster_whisper import WhisperModel

    crudo = subprocess.run(["ffmpeg", "-v", "error", "-i", str(ruta), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                           capture_output=True, check=True).stdout
    segmentos, _ = WhisperModel("large-v3", device="cpu", compute_type="int8").transcribe(
        np.frombuffer(crudo, dtype=np.float32), language="es", word_timestamps=True, vad_filter=True)
    return [(w.word, round(float(w.start), 2), round(float(w.end), 2)) for s in segmentos for w in s.words]


def por_frases(cuadro: str, asignacion: list) -> None:
    """asignacion: ["n=toma", …]. Each shot is cut from its take by its own lines (from the first word to the
    last), for takes that say several lines from different shots."""
    import json
    from pathlib import Path

    aqui = Path(__file__).resolve().parent
    ruta = aqui / cuadro / "planos.json"
    planos = json.loads(ruta.read_text(encoding="utf-8"))
    oidas, ultimo = {}, {}
    for x in sorted(asignacion, key=lambda x: int(x.split("=")[0])):
        n, toma = x.split("=")
        toma, _, desde_t = toma.partition("@")          # «21=tomas/x.mp4@8.0»: look for the line from second 8 onward
        p = next(p for p in planos if p["n"] == int(n))
        if toma not in oidas:
            oidas[toma] = oir_con_fin(aqui / cuadro / toma)
        from recortes import largo_de
        texto = " ".join(r["texto"] for r in p["replicas"])
        rec = corte_frase(texto, oidas[toma], largo_de(aqui / cuadro / toma),
                          desde_t=float(desde_t) if desde_t else ultimo.get(toma, 0.0))
        if rec is None:
            raise SystemExit(f"P{n}: no encuentro «{texto[:40]}» en {toma}")
        ultimo[toma] = rec[1]
        p.update({"elegida": toma, "recorte": rec})
        p.pop("oida", None)
        print(f"P{n}: {toma} {rec}")
    ruta.write_text(json.dumps(planos, ensure_ascii=False, indent=1), encoding="utf-8")


def main(cuadro: str, a: int, b: int, asignacion: list) -> None:
    """asignacion: ["camara=toma", …] (take relative to the scene's folder). Writes elegida and recorte to planos.json."""
    import json
    from pathlib import Path

    aqui = Path(__file__).resolve().parent
    cal = json.loads((ANIMATICA / "salida" / cuadro / "calendario.json").read_text(encoding="utf-8"))
    camaras = dict(x.split("=") for x in asignacion)
    palabras = {t: oir(aqui / cuadro / t) for t in set(camaras.values())}
    for t, ws in palabras.items():
        print(t, " ".join(f"{w.strip()}@{s}" for w, s in ws))
    ruta = aqui / cuadro / "planos.json"
    planos = json.loads(ruta.read_text(encoding="utf-8"))
    fines = {t: silencios(aqui / cuadro / t) for t in palabras}
    for n, (toma, rec) in cortes(cal, (a, b), camaras, palabras, fines).items():
        p = next(p for p in planos if p["n"] == n)
        p.update({"elegida": toma, "recorte": rec, "cobertura": f"P{a}-P{b}"})
        p.pop("oida", None)
        print(f"P{n}: {toma} {rec}")
    ruta.write_text(json.dumps(planos, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 2 and sys.argv[2] == "frases":       # python cobertura.py I-2 frases 9=tomas/x.mp4 10=tomas/y.mp4 …
        por_frases(sys.argv[1], sys.argv[3:])
        sys.exit()
    if len(sys.argv) < 5:
        raise SystemExit("Uso: python cobertura.py I-2 2 7 padre=tomas/A-padre-a.mp4 carlos=tomas/A-carlos-a.mp4")
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:])
