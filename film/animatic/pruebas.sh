#!/usr/bin/env bash
# Animatic tests that do not need Blender. Usage: ./pruebas.sh [pytest arguments]
cd "$(dirname "$0")"
exec uv run --with pyyaml --with numpy --with pillow --with soundfile --with pytest python -m pytest "${@:-pruebas}"
