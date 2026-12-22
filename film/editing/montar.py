"""Edits a scene at final quality: the chosen takes in the order of the animatic, and their sound.

Usage: python montar.py III-2         → III-2/III-2.mp4 (1920×1080, 24 fps, sound normalized to −16 LUFS)
       python montar.py I-2 1 8      → I-2/I-2-P01-P08.mp4 (just one fragment, for review)

Each shot lasts as long as its trim of the take (`recorte: [desde, hasta]`) or, without one, as long as in the
animatic; a shorter take is extended by freezing its last frame. The voices and effects of the timeline are
moved to the new timeline: they play at the same point of their shot. In shots with native audio, the take is
heard, not the animatic.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ANIMATICA = AQUI.parent / "animatic"            # the name in the published copy
if not ANIMATICA.is_dir():
    ANIMATICA = AQUI.parent / "animatica"
FPS = 24


def cargar(ruta: Path, solo: tuple | None = None) -> list:
    planos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    if solo:                                       # a fragment: the other shots are left out of the edit
        planos = [p if solo[0] <= p["n"] <= solo[1] else {**p, "fuera": True} for p in planos]
    sin = [f"P{p['n']}" for p in planos if not p.get("elegida") and not p.get("fuera")]
    if sin:
        raise SystemExit(f"falta la toma elegida en {', '.join(sin)}")
    return planos


def linea_de_tiempo(planos: list) -> list:
    t, salida = 0.0, []
    for p in planos:
        if p.get("fuera"):                        # shot removed from the edit: it has no duration and whatever plays in it is lost
            dur = 0.0
        else:
            dur = (p["recorte"][1] - p["recorte"][0]) if p.get("recorte") else p["duracion"]
            dur = round(dur * FPS) / FPS       # whole frames: otherwise picture and timeline drift apart
        salida.append({**p, "nuevo_inicio": round(t, 3), "dur": round(dur, 3)})
        t += dur
    return salida


MEDIO_FOTOGRAMA = 0.5 / FPS   # planos.json stores times with 3 decimals: a sound on the boundary does not change shot
OFF_DB = -9.0                 # the voice-over, quieter than the on-stage voices…
OFF_FILTRO = "highpass=f=200,lowpass=f=1600,aecho=0.8:0.6:35|70:0.3|0.2"   # …and as if from another room
QUEDA = 0.25                  # what is left to ring after the last word of a voice


def _plano_de(t: float, planos: list) -> dict:
    return next((p for p in planos if p["inicio"] - MEDIO_FOTOGRAMA <= t < p["inicio"] + p["duracion"] - MEDIO_FOTOGRAMA),
                planos[-1])


def reubicar(t: float, planos: list) -> float:
    p = _plano_de(t, planos)
    return round(p["nuevo_inicio"] + min(max(t - p["inicio"], 0.0), p["dur"] - 0.01), 3)


def sonidos(cal: dict, planos: list) -> list:
    """Each voice and effect: file (relative to the animatic), second in the edited scene (t), dB, the part of the
    file that plays (`desde`, `dur`; `dur` None = whole) and whether it is voice-over."""
    lista = []
    nativas = {r["texto"] for p in planos if p["audio"] == "nativo" for r in p.get("replicas", [])}
    for r in cal["replicas"]:
        p = _plano_de(r["inicio"], planos)
        if p.get("fuera") or p["audio"] == "nativo" or r.get("texto") in nativas:
            continue                                   # the Seedance take's voice plays (even if it falls on the boundary)
        off = bool(r.get("off"))
        for v in r["voces"]:
            lista.append({"archivo": v["audio"], "t": reubicar(r["inicio"], planos), "db": OFF_DB if off else 0.0,
                          "desde": v.get("recorte", 0.0),
                          "dur": v["duracion"] + QUEDA if "duracion" in v else None, "off": off})
    for e in cal["efectos"]:
        p = _plano_de(e["inicio"], planos)
        if p.get("fuera") or p.get("efectos") == "nativos":   # the take already has its effects (e.g. the knocks on the door)
            continue
        lista.append({"archivo": f"efectos/{e['nombre']}.wav", "t": reubicar(e["inicio"], planos), "db": e["vol"],
                      "desde": 0.0, "dur": None, "off": False})
    return lista


def _filtro(i: int, s: dict) -> str:
    trozo = f"atrim=start={s['desde']}" + (f":duration={s['dur']}" if s["dur"] else "") + ",asetpts=PTS-STARTPTS,"
    off = f"{OFF_FILTRO}," if s["off"] else ""
    return f"[{i + 1}:a]aresample=48000,{trozo}{off}volume={s['db']}dB,adelay={int(s['t'] * 1000)}:all=1[s{i}]"


def nombre(cuadro: str, solo: tuple | None) -> str:
    return f"{cuadro}-P{solo[0]:02d}-P{solo[1]:02d}" if solo else cuadro


def montar(cuadro: str, raiz: Path = AQUI, animatica: Path = ANIMATICA, solo: tuple | None = None) -> Path:
    planos = linea_de_tiempo(cargar(raiz / cuadro / "planos.json", solo))
    cal = json.loads((animatica / "salida" / cuadro / "calendario.json").read_text(encoding="utf-8"))
    salida = raiz / cuadro / f"{nombre(cuadro, solo)}.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        trozos = []
        for p in (p for p in planos if not p.get("fuera")):
            desde = p["recorte"][0] if p.get("recorte") else 0.0
            trozo = Path(tmp) / f"{p['n']:02d}.mp4"
            # a take without audio (generate_audio: false) has no track: silence is added; a short one is frozen
            audio = "[0:a]aresample=48000,apad[a]" if p["audio"] == "nativo" else "[1:a]anull[a]"
            entradas = ["-ss", str(desde), "-i", str(raiz / cuadro / p["elegida"]), "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
            # reframe (fractions of the take's picture, 16:9): e.g. leave someone at the edge out without regenerating
            e = p.get("encuadre")
            recorte = f"crop=iw*{e['ancho']}:iw*{e['ancho']}*9/16:iw*{e['x']}:ih*{e['y']}," if e else ""
            video = f"[0:v]{recorte}scale=1920:1080:flags=lanczos,fps={FPS},tpad=stop_mode=clone:stop_duration={p['dur']}[v0]"
            # cutaway: another take covers the picture between «desde» and «hasta» (seconds of the chosen take); the sound goes on
            insertos = p.get("insertos", [])
            for k, ins in enumerate(insertos):
                a, b = round(ins["desde"] - desde, 3), round(ins["hasta"] - desde, 3)
                entradas += ["-ss", str(ins["toma_desde"]), "-t", str(round(b - a, 3)), "-i", str(raiz / cuadro / ins["toma"])]
                video += (f";[{k + 2}:v]scale=1920:1080,fps={FPS},setpts=PTS-STARTPTS+{a}/TB[i{k}]"
                          f";[v{k}][i{k}]overlay=enable='between(t,{a},{b})':eof_action=pass[v{k + 1}]")
            video += f";[v{len(insertos)}]null[v]"
            subprocess.run(["ffmpeg", "-v", "error", "-y", *entradas, "-filter_complex", f"{video};{audio}",
                            "-map", "[v]", "-map", "[a]", "-t", str(p["dur"]), "-c:v", "libx264", "-crf", "16",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-ac", "2", str(trozo)], check=True)
            trozos.append(trozo)
        # Segments are joined with the concat filter, trimming each to its exact duration: with the concat demuxer and
        # -c copy each segment added 20-40 ms of extra AAC audio, the picture lagged and the timeline effects came
        # early (0.7 s by the end of I.1).
        imagen = Path(tmp) / "imagen.mp4"
        dur_trozos = [p["dur"] for p in planos if not p.get("fuera")]
        entradas_t = [x for t in trozos for x in ("-i", str(t))]
        partes = "".join(f"[{i}:v]trim=duration={d},setpts=PTS-STARTPTS,setsar=1,format=yuv420p[v{i}];"
                         f"[{i}:a]atrim=duration={d},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo[a{i}];"
                         for i, d in enumerate(dur_trozos))
        union = "".join(f"[v{i}][a{i}]" for i in range(len(trozos))) + f"concat=n={len(trozos)}:v=1:a=1[v][a]"
        subprocess.run(["ffmpeg", "-v", "error", "-y", *entradas_t, "-filter_complex", partes + union, "-map", "[v]",
                        "-map", "[a]", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac",
                        "-ar", "48000", str(imagen)], check=True)
        sons = sonidos(cal, planos)
        entradas = ["-i", str(imagen)] + [x for s in sons for x in ("-i", str(animatica / s["archivo"]))]
        filtros = [_filtro(i, s) for i, s in enumerate(sons)]
        mezcla = "".join(f"[s{i}]" for i in range(len(sons)))
        filtros.append(f"[0:a]{mezcla}amix=inputs={len(sons) + 1}:normalize=0:duration=first,"
                       "loudnorm=I=-16:TP=-1.5,aresample=48000[a]")
        subprocess.run(["ffmpeg", "-v", "error", "-y", *entradas, "-filter_complex", ";".join(filtros), "-map", "0:v",
                        "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", str(salida)], check=True)
    return salida


if __name__ == "__main__":
    if len(sys.argv) not in (2, 4):
        raise SystemExit(__doc__)
    print(montar(sys.argv[1], solo=(int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) == 4 else None))
