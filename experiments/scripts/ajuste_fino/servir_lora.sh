#!/usr/bin/env bash
# scripts/ajuste_fino/servir_lora.sh
# Converts the LoRA to GGUF and serves it with llama.cpp on top of Gemma 4 31B (UD-Q4_K_XL) on LORCA_SERVIDOR:8082
# (the address it listens on; 127.0.0.1 if the variable is unset).
# Usage (on the GPU machine): scripts/ajuste_fino/servir_lora.sh <carpeta-adaptador> [alias]
# Variables:
#   LORCA_PYTHON     interpreter for the conversion, with what convert_lora_to_gguf.py needs (default: python3)
#   LLAMACPP         llama.cpp folder with convert_lora_to_gguf.py (default: $HOME/llama.cpp)
#   LLAMACPP_IMAGEN  Docker image with the server (default: ghcr.io/ggml-org/llama.cpp:server-cuda, the project's
#                    official one; it has not been tested with this script)
set -euo pipefail
ADAPTADOR=$(realpath "$1"); ALIAS=${2:-gemma-4-31b-lorca}
SERVIDOR=${LORCA_SERVIDOR:-127.0.0.1}
PYTHON=${LORCA_PYTHON:-python3}
LLAMACPP=${LLAMACPP:-$HOME/llama.cpp}
IMAGEN=${LLAMACPP_IMAGEN:-ghcr.io/ggml-org/llama.cpp:server-cuda}
# The GGUF goes next to the folder, not inside: adaptador/ belongs to the training container user
GGUF="$ADAPTADOR.gguf"
if [ ! -f "$GGUF" ]; then
  "$PYTHON" "$LLAMACPP"/convert_lora_to_gguf.py --base "$HOME"/gemma-4-31B-it \
    --outtype bf16 --outfile "$GGUF" "$ADAPTADOR"
fi
docker rm -f lorca-gemma >/dev/null 2>&1 || true
docker run -d --rm --name lorca-gemma --runtime=nvidia --gpus all -p "$SERVIDOR":8082:8080 \
  -v "$HOME"/models/gguf:/models:ro -v "$GGUF":/lora.gguf:ro "$IMAGEN" \
  -m /models/gemma-4-31B-it-UD-Q4_K_XL.gguf --lora /lora.gguf --alias "$ALIAS" \
  -ngl 999 -c 8192 -np 1 --jinja --flash-attn on --host 0.0.0.0 --port 8080 >/dev/null
until curl -s -m 3 "http://$SERVIDOR:8082/health" | grep -q ok; do sleep 5; done
echo "listo: $ALIAS en http://$SERVIDOR:8082"
