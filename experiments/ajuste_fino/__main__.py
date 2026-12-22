"""Fine-tuning CLI. Data goes to LORCA_DATOS/entrenamiento/."""

import argparse
import json

from agente_lorca.config import datos
from ajuste_fino.conjunto import escribir_jsonl, leer_jsonl, registros, unidades
from ajuste_fino.seleccion import seleccionar


def carpeta():
    return datos() / "entrenamiento"


def preparar(_args) -> None:
    piezas = seleccionar(datos() / "obras")
    u = unidades(piezas)
    escribir_jsonl(carpeta() / "unidades.jsonl", u)
    print(f"{sum(not p.reservada for p in piezas)} obras entran, {sum(p.reservada for p in piezas)} reservadas; "
          f"{len(u)} unidades de encargo ({sum(x['clase'] == 'poema' for x in u)} poemas)")


def encargos(args) -> None:
    import anthropic
    from ajuste_fino.encargos import generar
    u = leer_jsonl(carpeta() / "unidades.jsonl")
    if args.limite:
        u = u[: args.limite]
    hechos = generar(u, carpeta() / "encargos.jsonl", anthropic.Anthropic(max_retries=4), hilos=args.hilos)
    print(f"{len(hechos)} de {len(u)} unidades con encargo")


def conjunto(args) -> None:
    piezas = seleccionar(datos() / "obras")
    u = leer_jsonl(carpeta() / "unidades.jsonl")
    hechos = {r["id"]: r["encargo"] for r in leer_jsonl(carpeta() / "encargos.jsonl") if "encargo" in r}
    generos = set(args.continuar.split(",")) if args.continuar else None
    entrenamiento, evaluacion = registros(piezas, u, hechos, generos_continuar=generos, peso_medido=args.peso_medido)
    escribir_jsonl(carpeta() / "entrenamiento.jsonl", entrenamiento)
    escribir_jsonl(carpeta() / "evaluacion.jsonl", evaluacion)
    palabras = sum(len((r.get("texto") or r["respuesta"]).split()) for r in entrenamiento)
    print(json.dumps({"entrenamiento": len(entrenamiento), "evaluacion": len(evaluacion), "palabras_entrenamiento": palabras}))


def copias(args) -> None:
    from pathlib import Path
    from ajuste_fino.copias import Indice, copiados
    indice = Indice([p.texto for p in seleccionar(datos() / "obras")])
    for ruta in args.resultados:
        for r in json.loads(Path(ruta).read_text()):
            c = copiados(r["texto"], indice)
            if c["secuencias"] or c["versos"]:
                print(f"{ruta} {r.get('tarea', r.get('id'))} {r.get('semilla', '')}: {c}")


def comparar(args) -> None:
    from pathlib import Path
    from ajuste_fino.comparar import encargos_reservados, generar_anthropic, generar_llama
    pares = encargos_reservados(leer_jsonl(carpeta() / "evaluacion.jsonl"), args.n)
    if args.anthropic:
        import anthropic
        cliente = anthropic.Anthropic(max_retries=4)
    salida = []
    for i, r in enumerate(pares):
        texto = (generar_anthropic(cliente, args.anthropic, r["sistema"], r["encargo"]) if args.anthropic
                 else generar_llama(args.url, r["sistema"], r["encargo"], semilla=1, modelo=args.modelo))
        salida.append({"id": f"reservada#{i + 1}", "modelo": args.modelo, "encargo": r["encargo"], "texto": texto})
    Path(args.salida).write_text(json.dumps(salida, ensure_ascii=False, indent=1))
    print(f"{len(salida)} textos de {args.modelo} en {args.salida}")


def ciega(args) -> None:
    from pathlib import Path
    from ajuste_fino.ciega import hoja_ciega
    resultados = {}
    for ruta in args.resultados:
        filas = json.loads(Path(ruta).read_text())
        resultados[filas[0]["modelo"]] = filas
    hoja, clave = hoja_ciega(resultados, args.semilla)
    destino = Path(args.resultados[0]).parent
    (destino / "ciega.md").write_text(hoja)
    (destino / "clave.json").write_text(json.dumps(clave, ensure_ascii=False, indent=1))
    print(f"{destino / 'ciega.md'} y {destino / 'clave.json'}")


if __name__ == "__main__":
    a = argparse.ArgumentParser(prog="ajuste_fino")
    sub = a.add_subparsers(dest="orden", required=True)
    sub.add_parser("preparar").set_defaults(f=preparar)
    e = sub.add_parser("encargos")
    e.add_argument("--hilos", type=int, default=8)
    e.add_argument("--limite", type=int, default=0)
    e.set_defaults(f=encargos)
    c = sub.add_parser("conjunto")
    c.add_argument("--continuar", default="", help="genres with continuous text, comma-separated (empty: all)")
    c.add_argument("--peso-medido", type=int, default=1, help="times each metered-verse prompt is included")
    c.set_defaults(f=conjunto)
    c = sub.add_parser("copias")
    c.add_argument("resultados", nargs="+")
    c.set_defaults(f=copias)
    g = sub.add_parser("comparar")
    g.add_argument("--modelo", required=True)
    g.add_argument("--url")
    g.add_argument("--anthropic")
    g.add_argument("--n", type=int, default=12)
    g.add_argument("--salida", required=True)
    g.set_defaults(f=comparar)
    h = sub.add_parser("ciega")
    h.add_argument("--semilla", type=int, default=7)
    h.add_argument("resultados", nargs="+")
    h.set_defaults(f=ciega)
    args = a.parse_args()
    args.f(args)
