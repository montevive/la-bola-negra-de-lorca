#!/usr/bin/env bash
# Unsloth test in the Spark container: upgrades Unsloth for Gemma 4 without touching torch/triton/bitsandbytes.
set -e
python -c "import importlib.metadata as m; print(chr(10).join(f\"{p}=={m.version(p)}\" for p in [\"torch\",\"torchvision\",\"triton\",\"bitsandbytes\"]))" > /tmp/fijos.txt
cat /tmp/fijos.txt
pip install -q --user --break-system-packages -c /tmp/fijos.txt "unsloth==2026.9.14" "unsloth_zoo>=2026.9.9" "transformers==5.5.0" "trl<=0.24.0" "peft>=0.18.1" 2>&1 | tail -5
python -c "import importlib.metadata as m; print({p: m.version(p) for p in [\"unsloth\",\"unsloth_zoo\",\"torch\",\"transformers\",\"peft\",\"bitsandbytes\",\"triton\"]})"
cd /tmp
exec python /trabajo/prueba_unsloth.py /modelo /trabajo/texto.md 2048,4096 4
