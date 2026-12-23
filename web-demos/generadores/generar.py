#!/usr/bin/env python3
"""Generates the data and the pictures of the demos of "What we learned", in the folder <id>/ of rutas.SALIDA.

    LORCA_FUENTES=<working repository> python3 web-demos/generadores/generar.py <id>|todas

Runs <id>.py, next to this file, which defines:

    def generar(fuentes: Path, destino: Path, puertas: dict) -> None

`fuentes` (the sources) is read and never touched. `destino` is an empty folder; if all goes well, it replaces
the one that was there. If the demo shows pictures, it leaves espera.webp there (16:9): it is what people see
while it loads. `todas` means all of them.

The gates are switches of the site's build. This repository has no list of them, and they are all open unless
you say LORCA_PUERTAS=cerradas (closed). If a gate leaves a demo out, it is not generated, and what this script
had generated is deleted. It knows its own folders by a file inside, .generado. It does not touch any other.

This script only uses the standard library. A generator that needs numpy or Pillow says so with `# /// script`
metadata and runs with uv, which may download the ones that are missing: with UV_OFFLINE=1 it only uses those
already on the computer.
"""

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import rutas

AQUI = Path(__file__).resolve().parent
MARCA = ".generado"
METADATOS = re.compile(r"(?m)^# /// script$\s(?P<cuerpo>(^#(| .*)$\s)+)^# ///$")

# The registry and the gates are in JavaScript, which is what the page uses: they are asked, not copied.
CONSULTA = """
const [registro, fichero] = process.argv.slice(1);
const { PRUEBAS, PUERTAS, estadoPrueba } = await import(registro);
const todas = valor => ({ ...Object.fromEntries(PUERTAS.map(p => [p, valor])), fragmento_eeuu: true });
const puertas = fichero ? (await import(fichero)).leerPuertas().puertas : todas(process.env.LORCA_PUERTAS !== 'cerradas');
console.log(JSON.stringify({ puertas, estados: Object.fromEntries(PRUEBAS.map(p => [p.id, estadoPrueba(p.id, puertas)])) }));
"""


def parar(mensaje: str):
    sys.exit(f"generar.py: {mensaje}")


def leer_registro() -> dict:
    """The gates in force and the state of each demo ('completa', 'parcial' or 'fuera': complete, partial or out)."""
    modo = os.environ.get("LORCA_PUERTAS", "")
    if modo not in ("", "abiertas", "cerradas"):
        parar(f"LORCA_PUERTAS solo admite «abiertas» o «cerradas», no «{modo}»")
    modulos = [m.as_uri() for m in (rutas.MODULOS / "registro.mjs", rutas.PUERTAS) if m]
    r = subprocess.run(["node", "--input-type=module", "-e", CONSULTA, *modulos], capture_output=True, text=True)
    if r.returncode:
        parar(f"no se ha podido leer el registro de pruebas:\n{r.stderr}")
    return json.loads(r.stdout)


def leer_fuentes() -> Path:
    valor = os.environ.get("LORCA_FUENTES")
    if not valor:
        parar("falta LORCA_FUENTES: la carpeta del repositorio de trabajo, con ejecuciones/ y research_notes/")
    fuentes = Path(valor).expanduser().resolve()
    if not fuentes.is_dir():
        parar(f"LORCA_FUENTES no es una carpeta: {valor}")
    return fuentes


def orden(script: Path) -> list[str]:
    """The Python that runs the generator: this one or, if it asks for packages, one from uv that has them."""
    m = METADATOS.search(script.read_text(encoding="utf-8"))
    if not m:
        return [sys.executable]
    toml = "".join(linea[2:] if linea.startswith("# ") else linea[1:] for linea in m["cuerpo"].splitlines(keepends=True))
    paquetes = [a for p in tomllib.loads(toml).get("dependencies", []) for a in ("--with", p)]
    return ["uv", "run", "--no-project", "--quiet", *paquetes, "python"]


def quitar(carpeta: Path) -> str | None:
    """Deletes a generated folder. Returns the reason if it cannot: this script did not create it."""
    if carpeta.exists():
        if not (carpeta / MARCA).is_file():
            return f"{carpeta.name}/ no tiene {MARCA}: no la ha creado este script y no se toca"
        shutil.rmtree(carpeta)
    return None


def una(id_: str, estado: str, script: Path, destino: Path, fuentes: Path, puertas: dict) -> tuple[bool, str]:
    """Generates a demo, or deletes its folder if it is out. Returns whether it went well and what to say."""
    final = destino / id_
    if estado == "fuera":
        habia = final.exists()
        motivo = quitar(final)
        return (False, motivo) if motivo else (True, f"{id_}: fuera por sus puertas{', borrada' if habia else ''}")
    if final.exists() and not (final / MARCA).is_file():
        return False, f"{id_}/ no tiene {MARCA}: no la ha creado este script y no se toca"
    with tempfile.TemporaryDirectory(prefix=f"lorca-{id_}-") as tmp:
        nueva = Path(tmp) / id_
        nueva.mkdir()
        encargo = {"script": str(script), "fuentes": str(fuentes), "destino": str(nueva), "puertas": puertas}
        r = subprocess.run([*orden(script), str(Path(__file__).resolve()), "--encargo", json.dumps(encargo)],
                           capture_output=True, text=True)
        if r.returncode:
            return False, f"{id_}: ha fallado\n{r.stdout}{r.stderr}".rstrip()
        (nueva / MARCA).write_text(json.dumps({"puertas": puertas}) + "\n", encoding="utf-8")
        # Copy next to it and rename: if it is cut short, no folder is left half done and the old one is not lost.
        copia = destino / f".{id_}.copia"
        shutil.rmtree(copia, ignore_errors=True)
        try:
            shutil.copytree(nueva, copia)
        except OSError as error:
            shutil.rmtree(copia, ignore_errors=True)
            return False, f"{id_}: no se ha podido copiar\n{error}"
        quitar(final)
        copia.rename(final)
    peso = sum(f.stat().st_size for f in final.rglob("*") if f.is_file() and f.name != MARCA)
    return True, f"{r.stdout}{id_}: {peso / 1000:.0f} KB{', a medias' if estado == 'parcial' else ''}"


def cumplir(encargo: dict) -> None:
    """Inside the child process: imports the generator and calls it."""
    ruta = Path(encargo["script"])
    sys.path.insert(0, str(ruta.parent))
    especificacion = importlib.util.spec_from_file_location(ruta.stem, ruta)
    modulo = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(modulo)
    modulo.generar(Path(encargo["fuentes"]), Path(encargo["destino"]), encargo["puertas"])


def main() -> None:
    p = argparse.ArgumentParser(description="Generates the files of one demo, or of all of them, from LORCA_FUENTES.")
    p.add_argument("id", nargs="?", help="id of the demo, or `todas` for all of them")
    p.add_argument("--generadores", type=Path, default=AQUI, help="folder with the <id>.py files")
    p.add_argument("--destino", type=Path, default=rutas.SALIDA, help="folder in which it leaves the one of each demo")
    p.add_argument("--encargo", type=json.loads, help=argparse.SUPPRESS)
    a = p.parse_args()
    if a.encargo:
        return cumplir(a.encargo)
    if not a.id:
        p.error("falta el id de la prueba, o «todas»")

    registro = leer_registro()
    estados = registro["estados"]
    if a.id != "todas" and a.id not in estados:
        parar(f"no hay ninguna prueba «{a.id}». Son: {', '.join(estados)}")
    fuentes = leer_fuentes()
    ids = list(estados) if a.id == "todas" else [a.id]
    scripts = {i: a.generadores / f"{i}.py" for i in ids}
    sin_generador = [i for i in ids if estados[i] != "fuera" and not scripts[i].is_file()]
    if sin_generador and a.id != "todas":
        parar(f"falta el generador {scripts[a.id].name}")

    pendientes = [i for i in ids if i not in sin_generador]
    with ThreadPoolExecutor() as hilos:
        resultados = list(hilos.map(
            lambda i: una(i, estados[i], scripts[i], a.destino, fuentes, registro["puertas"]), pendientes))
    for bien, mensaje in resultados:
        print(mensaje, file=sys.stdout if bien else sys.stderr)
    if sin_generador:
        print(f"sin generador: {', '.join(sin_generador)}")
    if not all(bien for bien, _ in resultados):
        sys.exit(1)


if __name__ == "__main__":
    main()
