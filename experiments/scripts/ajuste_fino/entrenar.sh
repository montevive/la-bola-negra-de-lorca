#!/usr/bin/env bash
# Trains the LoRA on the GPU machine inside the Unsloth container for the Spark.
# Usage (on the GPU machine, from the repo): scripts/ajuste_fino/entrenar.sh <datos> <salida> [entrenar.py options]
# The image dates from January and does not know Gemma 4: Unsloth is upgraded without touching NVIDIA's torch,
# triton or bitsandbytes.
set -euo pipefail
DATOS=$(realpath "$1"); SALIDA=$(realpath -m "$2"); shift 2
REPO=$(cd "$(dirname "$0")/../.." && pwd)
mkdir -p "$SALIDA" && chmod a+rwx "$SALIDA"
# In the published copy the agente_lorca package is not in this tree but next to it, in agent/
AGENTE=()
if [ ! -d "$REPO/agente_lorca" ]; then
  AGENTE=(-v "$(cd "$REPO/../agent" && pwd)":/agente:ro -e PYTHONPATH=/agente)
fi
docker run --rm --name lorca-entrenamiento --runtime=nvidia --gpus all --ipc=host --ulimit memlock=-1 \
  -e TQDM_DISABLE=1 \
  -v "$HOME"/gemma-4-31B-it:/modelo:ro -v "$REPO":/repo:ro -v "$DATOS":/datos:ro -v "$SALIDA":/salida ${AGENTE[@]+"${AGENTE[@]}"} \
  --entrypoint bash unsloth/unsloth:dgxspark-latest -c '
    set -e
    python -c "import importlib.metadata as m; print(chr(10).join(f\"{p}=={m.version(p)}\" for p in [\"torch\",\"torchvision\",\"triton\",\"bitsandbytes\"]))" > /tmp/fijos.txt
    pip install -q --user --break-system-packages -c /tmp/fijos.txt "unsloth==2026.9.14" "unsloth_zoo==2026.9.9" "transformers==5.5.0" "trl<=0.24.0" "peft==0.18.1"
    cd /tmp && exec python /repo/ajuste_fino/entrenar.py --modelo /modelo --datos /datos --salida /salida "$@"' _ "$@" \
  2>&1 | tee -a "$SALIDA/entrenamiento.log"
