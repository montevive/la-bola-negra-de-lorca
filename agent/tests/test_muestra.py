"""The README's sample simulation runs from start to finish with no key: one scripted day on an invented corpus."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
# In the published copy the sample is in sample/; in this repository, in publico/agent/sample/
MUESTRA = next((c for c in (RAIZ / "sample", RAIZ / "publico" / "agent" / "sample") if c.is_dir()), RAIZ / "sample")


def test_la_muestra_corre_sin_clave(tmp_path):
    datos = shutil.copytree(MUESTRA, tmp_path / "sample")
    entorno = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"} | {"LORCA_DATOS": str(datos)}
    orden = [sys.executable, "-m", "agente_lorca", "nueva", "--dias", "1", "--simular", str(datos / "guion")]
    r = subprocess.run(orden, cwd=RAIZ, env=entorno, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    assert "112 palabras nuevas" in r.stdout
    assert "Manuscrito: 134 palabras" in r.stdout

    (ejecucion,) = (datos / "ejecuciones").iterdir()
    piezas = json.loads((ejecucion / "manuscrito" / "indice.json").read_text())["piezas"]
    nuevas = [p for p in piezas if p["origen"] == "nueva"]
    assert len(nuevas) == 1
    assert [v["clase"] for v in nuevas[0]["versiones"]] == ["escritura", "revision"]
    notas = [json.loads(l) for l in (ejecucion / "cuaderno.jsonl").read_text().splitlines()]
    assert [n["tipo"] for n in notas] == ["idea", "diario"]

    eventos = [json.loads(l) for l in (ejecucion / "bitacora_tecnica.jsonl").read_text().splitlines()]
    resultados = [e["datos"] for e in eventos if e["tipo"] == "resultado"]
    assert [d["nombre"] for d in resultados] == [
        "buscar_en_obras", "anotar_en_cuaderno", "escribir_pieza", "revisar_pieza", "terminar_jornada"]
    assert not [d for d in resultados if d["es_error"]]
    assert "0 coincidencias" not in resultados[0]["texto"]
    # The spending comes from the script, not from the API
    assert {e["datos"]["modelo"] for e in eventos if e["tipo"] == "respuesta"} == {"guion"}
    assert json.loads((ejecucion / "estado.json").read_text())["coste"]["usd"] == 0
