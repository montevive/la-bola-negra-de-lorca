"""End to end in a temporary folder: shot list → pending voices → registration → video; and the shot cache."""

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import soundfile

AQUI = Path(__file__).resolve().parent.parent
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
pytestmark = pytest.mark.skipif(not Path(BLENDER).exists(), reason="hace falta Blender")

ESCALETA = """= I.2 Despacho  decorado: prueba
@ Padre sentado butaca · Carlos fuera puerta
[P1 general]
PADRE. Adelante.
> Carlos: entrar puerta; andar ante-mesa
PADRE. *(Sin levantar los ojos del periódico.)* Siéntate.
"""
OBRA = "## Acto primero\n#### Cuadro primero\n#### Cuadro segundo\nPADRE. Adelante.\nPADRE. *(Sin levantar.)* Siéntate.\n"


def orden(raiz, *args):
    entorno = {**os.environ, "ANIMATICA_RAIZ": str(raiz), "ANIMATICA_OBRA": str(raiz / "obra.md")}
    return subprocess.run([sys.executable, str(AQUI / "animatica.py"), *args], env=entorno, capture_output=True, text=True)


def test_de_punta_a_punta(tmp_path):
    for carpeta in ("escaleta", "decorados", "voces", "efectos"):
        (tmp_path / carpeta).mkdir()
    (tmp_path / "escaleta" / "I-2-despacho.txt").write_text(ESCALETA, encoding="utf-8")
    (tmp_path / "obra.md").write_text(OBRA, encoding="utf-8")
    (tmp_path / "reparto.yaml").write_text(
        "Padre: {voz: {tipo: element, id: p}, estatura: 1.78}\nCarlos: {voz: {tipo: element, id: c}}\n", encoding="utf-8")
    subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python",
                    str(AQUI / "pruebas" / "blender" / "decorado_prueba.py"), "--", str(tmp_path / "decorados" / "prueba.blend")],
                   check=True, capture_output=True)

    primera = orden(tmp_path, "I-2")
    assert primera.returncode == 2, primera.stdout + primera.stderr
    pendientes = json.loads((tmp_path / "voces" / "pendientes.json").read_text(encoding="utf-8"))
    assert [p["texto"] for p in pendientes] == ["Adelante.", "Siéntate."]

    for p in pendientes:
        wav = tmp_path / f"{p['huella']}.wav"
        t = np.arange(int(0.9 * 44100)) / 44100
        soundfile.write(wav, (0.3 * np.sin(2 * np.pi * 220 * t)).astype(np.float32), 44100)
        assert orden(tmp_path, "registrar", p["huella"], str(wav), "--trabajo", "t").returncode == 0

    segunda = orden(tmp_path, "I-2")
    assert segunda.returncode == 0, segunda.stdout + segunda.stderr
    video = tmp_path / "salida" / "I-2.mp4"
    cal = json.loads((tmp_path / "salida" / "I-2" / "calendario.json").read_text(encoding="utf-8"))
    duracion = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                     str(video)], capture_output=True, text=True, check=True).stdout)
    assert duracion == pytest.approx(cal["duracion"], abs=0.15)

    cache = tmp_path / "salida" / "I-2" / "planos"
    assert not list(cache.rglob("*.png"))                  # the cache stores one video per shot, not loose frames
    clip = next(cache.rglob("plano.mp4"))
    antes = clip.stat().st_mtime
    tercera = orden(tmp_path, "I-2")
    assert tercera.returncode == 0 and "renderizados" not in tercera.stdout
    assert clip.stat().st_mtime == antes


def test_comprobar_informa_de_los_errores(tmp_path):
    (tmp_path / "escaleta").mkdir()
    (tmp_path / "decorados").mkdir()
    (tmp_path / "escaleta" / "I-2-despacho.txt").write_text(ESCALETA.replace("andar ante-mesa", "andar balcón"), encoding="utf-8")
    (tmp_path / "obra.md").write_text(OBRA, encoding="utf-8")
    (tmp_path / "reparto.yaml").write_text("Padre: {}\nCarlos: {}\n", encoding="utf-8")
    (tmp_path / "decorados" / "prueba.json").write_text(json.dumps({
        "nombre": "prueba", "camaras": {"general": {}}, "objetos": {}, "luces": ["tarde"],
        "marcas": {"butaca": {"pos": [0, 1, 0], "angulo": 0, "asiento": 0.48},
                   "ante-mesa": {"pos": [0, -1, 0], "angulo": 3.1416},
                   "puerta": {"pos": [-2, -2, 0], "angulo": 3.1416, "puerta": True}}}), encoding="utf-8")
    r = orden(tmp_path, "comprobar", "I-2")
    assert r.returncode == 1 and "I-2-despacho.txt:5: el decorado no tiene la marca «balcón»" in r.stdout


def test_cuadros_pedidos():
    from animatica import CUADROS, cuadros_pedidos
    assert cuadros_pedidos([]) == CUADROS
    assert cuadros_pedidos(["III-2"]) == ["III-2"]
    with pytest.raises(SystemExit, match="III-9"):
        cuadros_pedidos(["III-9"])


def test_formato_de_salida():
    from animatica import formato
    assert formato(eevee=False) == ("", 1280, 720)
    assert formato(eevee=True) == ("-eevee", 1920, 1080)
    assert formato(eevee=True, p480=True) == ("-eevee-480p", 854, 480)   # to review shots: fast


def test_construir_pasa_personas(tmp_path, monkeypatch):
    import animatica
    ordenes = []

    def falso(orden, **_):
        ordenes.append(orden)
        (tmp_path / "x.blend").write_bytes(b"")
        return subprocess.CompletedProcess(orden, 0, "", "")
    monkeypatch.setattr(animatica.subprocess, "run", falso)
    animatica.construir("plancha", tmp_path / "cal.json", tmp_path / "x.blend", False, True, (854, 480), personas=True)
    animatica.construir("plancha", tmp_path / "cal.json", tmp_path / "x.blend", False, True, (854, 480))
    assert "--personas" in ordenes[0] and "--personas" not in ordenes[1]


def test_falta_modelo_antes_de_blender(tmp_path, capsys):
    import animatica
    cal = {"personajes": {"Madre": {"modelo": str(tmp_path / "madre.blend")}, "Padre": {}}}
    with pytest.raises(SystemExit):
        animatica.modelos(cal)
    assert "Madre" in capsys.readouterr().out
    (tmp_path / "madre.blend").write_bytes(b"x")
    assert animatica.modelos(cal) == [tmp_path / "madre.blend"]


def test_la_obra_se_busca_en_la_variable_en_la_simulacion_y_en_la_copia(tmp_path, monkeypatch):
    import animatica
    aqui = tmp_path / "film" / "animatic"
    monkeypatch.delenv("ANIMATICA_OBRA", raising=False)
    assert animatica.ruta_obra(aqui) == tmp_path / "play" / "obra_final.md"      # the published copy
    (tmp_path / "obra_final.md").write_text("x", encoding="utf-8")
    assert animatica.ruta_obra(tmp_path / "video" / "animatica") == tmp_path / "obra_final.md"   # the simulation
    monkeypatch.setenv("ANIMATICA_OBRA", str(tmp_path / "otra.md"))
    assert animatica.ruta_obra(aqui) == tmp_path / "otra.md"
