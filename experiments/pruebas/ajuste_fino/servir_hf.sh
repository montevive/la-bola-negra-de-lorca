#!/usr/bin/env bash
# Serves the LoRA with transformers (servir_hf.py) in the Unsloth container, on LORCA_SERVIDOR:8083
# (the address it listens on; 127.0.0.1 if the variable is unset).
# Usage (on the GPU machine, from the repo): pruebas/ajuste_fino/servir_hf.sh <adaptador>
set -euo pipefail
ADAPTADOR=$(realpath "$1")
SERVIDOR=${LORCA_SERVIDOR:-127.0.0.1}
REPO=$(cd "$(dirname "$0")/../.." && pwd)
docker rm -f lorca-hf >/dev/null 2>&1 || true
docker run -d --rm --name lorca-hf --runtime=nvidia --gpus all --ipc=host --ulimit memlock=-1 -e TQDM_DISABLE=1 \
  -p "$SERVIDOR":8083:8083 -v "$HOME"/gemma-4-31B-it:/modelo:ro -v "$REPO":/repo:ro -v "$ADAPTADOR":/adaptador:ro \
  --entrypoint bash unsloth/unsloth:dgxspark-latest -c '
    set -e
    python -c "import importlib.metadata as m; print(chr(10).join(f\"{p}=={m.version(p)}\" for p in [\"torch\",\"torchvision\",\"triton\",\"bitsandbytes\"]))" > /tmp/fijos.txt
    pip install -q --user --break-system-packages -c /tmp/fijos.txt "unsloth==2026.9.14" "unsloth_zoo==2026.9.9" "transformers==5.5.0" "trl<=0.24.0" "peft==0.18.1"
    cd /tmp && exec python -u /repo/pruebas/ajuste_fino/servir_hf.py /modelo /adaptador 8083' >/dev/null
until curl -s -m 3 "http://$SERVIDOR:8083/health" | grep -q ok; do
  docker ps -q -f name=lorca-hf | grep -q . || { echo "el contenedor ha muerto"; exit 1; }
  sleep 10
done
echo "listo: LoRA con transformers en http://$SERVIDOR:8083 (modelo «base» = sin LoRA)"
