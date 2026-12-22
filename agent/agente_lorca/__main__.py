"""Agent "Lorca, summer of 1936": finishes «La bola negra» day by day.

uv run python -m agente_lorca perfil
uv run python -m agente_lorca nueva [--dias N] [--max-dias N] [--presupuesto-usd X] [--semilla N] [--modelo M] [--simular DIR]
uv run python -m agente_lorca reanudar ID [--dias N] [--presupuesto-usd X] [--simular DIR]
uv run python -m agente_lorca informe ID
"""

import argparse
import sys
from pathlib import Path

from agente_lorca import perfil
from agente_lorca.config import Config
from agente_lorca.ejecucion import Ejecucion
from agente_lorca.proveedor import ClienteAnthropic, ClienteGuion


def _proveedor(args, cfg: Config):
    if args.simular:
        return ClienteGuion(Path(args.simular))
    return ClienteAnthropic(cfg)


def _ajustes(args) -> dict:
    return {
        "limites.max_dias": getattr(args, "max_dias", None),
        "limites.presupuesto_usd": getattr(args, "presupuesto_usd", None),
        "simulacion.semilla": getattr(args, "semilla", None),
        "modelo.agente": getattr(args, "modelo", None),
        "modelo.oyente": getattr(args, "modelo", None),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="agente_lorca", description="Lorca, in the summer of 1936, finishes «La bola negra».")
    sub = parser.add_subparsers(dest="orden", required=True)

    sub.add_parser("perfil", help="generate the alternate-history profile from Lorca's profile")

    nueva = sub.add_parser("nueva", help="start a new run")
    nueva.add_argument("--id")
    nueva.add_argument("--dias", type=int, help="how many days to run now (the run can be resumed later)")
    nueva.add_argument("--max-dias", type=int)
    nueva.add_argument("--presupuesto-usd", type=float)
    nueva.add_argument("--semilla", type=int)
    nueva.add_argument("--modelo")
    nueva.add_argument("--simular", help="folder with scripted responses: does not call the API")

    reanudar = sub.add_parser("reanudar", help="continue a run")
    reanudar.add_argument("id")
    reanudar.add_argument("--dias", type=int)
    reanudar.add_argument("--max-dias", type=int)
    reanudar.add_argument("--presupuesto-usd", type=float)
    reanudar.add_argument("--simular")

    informe = sub.add_parser("informe", help="run summary and logs in Markdown")
    informe.add_argument("id")

    args = parser.parse_args(argv)
    cfg = Config.cargar(_ajustes(args))

    if args.orden == "perfil":
        problemas = perfil.generar(Path(cfg.rutas["perfil"]), Path(cfg.rutas["perfil_ucronico"]))
        if problemas:
            print("El perfil saneado aún tiene anacronismos:\n" + "\n".join(problemas), file=sys.stderr)
            return 1
        print(f"Perfil ucrónico en {cfg.rutas['perfil_ucronico']}")
        return 0

    if args.orden == "nueva":
        ejecucion = Ejecucion.nueva(cfg, _proveedor(args, cfg), args.id)
        print(f"Ejecución {ejecucion.estado['id']} en {ejecucion.carpeta}")
    else:
        carpeta = Path(cfg.rutas["ejecuciones"]) / args.id
        if not carpeta.exists():
            print(f"No existe la ejecución {carpeta}", file=sys.stderr)
            return 1
        simular = getattr(args, "simular", None)
        proveedor = ClienteGuion(Path(simular)) if simular else None
        ejecucion = Ejecucion.abrir(carpeta, proveedor, _ajustes(args))
        if args.orden == "informe":
            print(ejecucion.informe())
            return 0
        ejecucion.proveedor = proveedor or ClienteAnthropic(ejecucion.cfg)

    resultado = ejecucion.correr(args.dias)
    print(ejecucion.informe())
    print(f"Resultado: {resultado}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
