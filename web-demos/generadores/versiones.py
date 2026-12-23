"""The versions of the manuscript that the agent left: what the browser needs to compare any two of them.

Leaves in the destination datos.json, with the pieces in the order of the play, and a <piece>.json with its
versions, each with its text and the note the agent wrote when it saved it. Titles and notes have their
translation (textos/versiones.en.json); the text of the play is only in Spanish.

The two pieces that start with Lorca's sheets are written only if the gate `fragmento_eeuu` is open.
"""

import json
from pathlib import Path

import rutas

TRADUCCION = rutas.TEXTOS / "versiones.en.json"
MANUSCRITO = Path("ejecuciones/20261004-115906-s1929/manuscrito")
DE_LORCA = "manuscrito-1936"


def generar(fuentes: Path, destino: Path, puertas: dict) -> None:
    ingles = json.loads(TRADUCCION.read_text(encoding="utf-8"))
    indice = json.loads((fuentes / MANUSCRITO / "indice.json").read_text(encoding="utf-8"))
    piezas = [p for p in indice["piezas"] if p["origen"] != DE_LORCA or puertas.get("fragmento_eeuu") is True]
    faltan = []

    def traducir(grupo: str, texto: str) -> str:
        if not ingles[grupo].get(texto):
            faltan.append(texto)
        return ingles[grupo].get(texto, "")

    def guardar(nombre: str, datos: list) -> None:
        (destino / nombre).write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    for p in piezas:
        versiones = []
        for v in p["versiones"]:
            texto = (fuentes / MANUSCRITO / p["id"] / f"v{v['n']:03}.md").read_text(encoding="utf-8")
            # The agent did not write the first version of the sheets: the note there was put by the program.
            nota = {} if v["clase"] == "inicial" else {"nota": v["nota"], "en": traducir("notas", v["nota"])}
            versiones.append({"n": v["n"], "dia": v["dia"], "texto": texto, **nota})
        guardar(f"{p['id']}.json", versiones)
    guardar("datos.json", [{"id": p["id"], "acto": p["acto"], "titulo": p["titulo"], "en": traducir("titulos", p["titulo"]),
                            "deLorca": p["origen"] == DE_LORCA} for p in piezas])
    if faltan:
        raise ValueError(f"falta en {TRADUCCION.name}: {'; '.join(faltan)}")
    print(f"versiones: {len(piezas)} piezas y {sum(len(p['versiones']) for p in piezas)} versiones")
