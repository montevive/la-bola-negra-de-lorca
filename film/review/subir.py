"""PUT of each file to its Higgsfield upload_url. media_upload returns a huge response that does not fit in the
conversation: ask for 20 names (the real ones and «relleno-N», filler) so that it is saved to a file, and cut
the first N entries from it into resp.json ({"uploads": [...]}, in the same order as the names). Then,
media_confirm.

Usage: python subir.py resp.json <carpeta> subidos.json nombre1 [nombre2 …]   → prints «name code media_id»
"""

import json
import subprocess
import sys
from pathlib import Path

if len(sys.argv) < 5:
    raise SystemExit("uso: subir.py resp.json <carpeta> subidos.json nombre1 [nombre2 …]")
resp, carpeta, salida, nombres = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4:]
mapa = json.loads(salida.read_text()) if salida.exists() else {}
for u, nombre in zip(json.load(open(resp))["uploads"], nombres, strict=True):
    local = carpeta / nombre
    if not local.exists():
        print("falta", nombre)
        continue
    r = subprocess.run(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}", "-X", "PUT", "-H",
                        f"Content-Type: {u.get('content_type', 'image/png')}", "--data-binary", f"@{local}", u["upload_url"]],
                       capture_output=True, text=True)
    print(nombre, r.stdout, u["media_id"])
    if r.stdout == "200":
        mapa[nombre] = u["media_id"]
salida.write_text(json.dumps(mapa, indent=1))
