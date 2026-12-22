#!/usr/bin/env bash
# Launches generar_hf.py in the Unsloth container on the Spark, with the same versions as the training.
# Usage (on the GPU machine, from the repo): pruebas/ajuste_fino/generar_hf.sh <adaptador> <encargos.json> <output folder>
set -euo pipefail
ADAPTADOR=$(realpath "$1"); ENCARGOS=$(realpath "$2"); SALIDA=$(realpath -m "$3")
REPO=$(cd "$(dirname "$0")/../.." && pwd)
mkdir -p "$SALIDA" && chmod a+rwx "$SALIDA"
docker run --rm --name lorca-generar-hf --runtime=nvidia --gpus all --ipc=host --ulimit memlock=-1 -e TQDM_DISABLE=1 \
  -v "$HOME"/gemma-4-31B-it:/modelo:ro -v "$REPO":/repo:ro -v "$ADAPTADOR":/adaptador:ro \
  -v "$ENCARGOS":/encargos.json:ro -v "$SALIDA":/salida \
  --entrypoint bash unsloth/unsloth:dgxspark-latest -c '
    set -e
    python -c "import importlib.metadata as m; print(chr(10).join(f\"{p}=={m.version(p)}\" for p in [\"torch\",\"torchvision\",\"triton\",\"bitsandbytes\"]))" > /tmp/fijos.txt
    pip install -q --user --break-system-packages -c /tmp/fijos.txt "unsloth==2026.9.14" "unsloth_zoo==2026.9.9" "transformers==5.5.0" "trl<=0.24.0" "peft==0.18.1"
    cd /tmp && exec python /repo/pruebas/ajuste_fino/generar_hf.py /modelo /adaptador /encargos.json /salida/generar_hf.json' \
  2>&1 | tee "$SALIDA/generar_hf.log"
