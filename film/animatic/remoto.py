"""The GPU machine for heavy computation (Whisper large-v3), with the rules of the escena-seedance skill: GPU 0 only
(with a single GPU any power limit is fine; both at once only with both at 200 W or less, which is set with
`sudo nvidia-smi -pl 200` and is lost on reboot), memory bounded with systemd-run and a maximum run time.
It is reached over ssh by the name in ANIMATICA_HOST; without that variable it is not used and everything runs
locally.

Usage: python remoto.py comprobar   → exits with 0 if it can be used, with 1 if not
"""

import json
import os
import subprocess
import sys
from pathlib import Path

HOST, CARPETA, LIMITE_W = os.environ.get("ANIMATICA_HOST", ""), "lorca-labios", 200.0
AQUI = Path(__file__).resolve().parent


def potencia_ok(salida: str, gpus: int = 1) -> bool:
    """With one GPU it is enough for nvidia-smi to respond; with two, both must be at LIMITE_W or less (otherwise the UPS
    trips)."""
    valores = [float(x) for x in salida.split()]
    if gpus == 1:
        return len(valores) >= 1
    return len(valores) >= 2 and all(v <= LIMITE_W for v in valores)


def ssh(orden: str, timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(["ssh", "-o", "ConnectTimeout=8", "-o", "BatchMode=yes", HOST, orden], capture_output=True,
                          text=True, timeout=timeout)


def motivo() -> str:
    """Why the GPU machine cannot be used."""
    return f"{HOST} no responde" if HOST else "la variable ANIMATICA_HOST no está definida"


def disponible() -> bool:
    if not HOST:
        return False
    try:
        r = ssh("nvidia-smi --query-gpu=power.limit --format=csv,noheader,nounits")
    except (subprocess.TimeoutExpired, OSError):
        return False
    return r.returncode == 0 and potencia_ok(r.stdout)


def transcribir(rutas: list) -> dict:
    if not disponible():
        raise RuntimeError(f"{motivo()}: no se lanza allí")
    ssh(f"mkdir -p {CARPETA}/voces")
    subprocess.run(["rsync", "-a", *map(str, rutas), f"{HOST}:{CARPETA}/voces/"], check=True)
    subprocess.run(["rsync", "-a", str(AQUI / "whisper_center.py"), f"{HOST}:{CARPETA}/"], check=True)
    nombres = " ".join(f"voces/{Path(r).name}" for r in rutas)
    r = ssh(f"cd {CARPETA} && CUDA_VISIBLE_DEVICES=0 timeout 2h systemd-run --user --scope -q -p MemoryMax=56G "
            f"$HOME/.local/bin/uv run -q --with faster-whisper --with nvidia-cublas-cu12 --with 'nvidia-cudnn-cu12>=9,<10' "
            f"python whisper_center.py {nombres}", timeout=7300)
    if r.returncode:
        raise RuntimeError(f"Whisper en {HOST} falló:\n{r.stderr[-2000:]}")
    return json.loads(r.stdout.strip().splitlines()[-1])


if __name__ == "__main__":
    if sys.argv[1:] == ["comprobar"]:
        ok = disponible()
        print(f"{HOST} disponible (GPU 0)" if ok else motivo())
        sys.exit(0 if ok else 1)
    raise SystemExit(__doc__)
