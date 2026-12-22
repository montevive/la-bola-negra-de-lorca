#!/usr/bin/env bash
# The animatic of "La bola negra de Lorca". Usage: ./animatica.sh <orden> … (see animatica.py)
cd "$(dirname "$0")"
exec uv run --with pyyaml --with numpy --with pillow --with soundfile --with faster-whisper python animatica.py "$@"
