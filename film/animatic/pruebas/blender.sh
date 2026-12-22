#!/usr/bin/env bash
# Tests that run inside Blender, without a UI. Usage: pruebas/blender.sh [pruebas/blender/prueba_x.py …]
cd "$(dirname "$0")/.."
BLENDER=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
pruebas=("$@")
[ ${#pruebas[@]} -eq 0 ] && pruebas=(pruebas/blender/prueba_*.py)
fallos=0
for p in "${pruebas[@]}"; do
  if salida=$("$BLENDER" -b --factory-startup --python-exit-code 1 --python "$p" 2>&1); then
    echo "OK     $p"
  else
    echo "FALLO  $p"; echo "$salida" | tail -25; fallos=$((fallos + 1))
  fi
done
exit $fallos
