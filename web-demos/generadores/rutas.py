"""Where the modules and texts that the generators read are, and where they leave their files.

The same code lives in two places. In the site, the modules are in src/lib/pruebas/. In the public repository,
in the folder that contains this one, and there is no page to build and no gates to check.
"""

from pathlib import Path

AQUI = Path(__file__).resolve().parent
WEB = AQUI.parent.parent

if (AQUI.parent / "registro.mjs").is_file():        # the public repository
    MODULOS, TEXTOS, SALIDA, PUERTAS = AQUI.parent, AQUI.parent / "textos", AQUI.parent / "salida", None
else:
    MODULOS, TEXTOS, SALIDA = WEB / "src" / "lib" / "pruebas", WEB / "src" / "textos", WEB / "public" / "pruebas"
    PUERTAS = WEB / "src" / "lib" / "puertas.mjs"
