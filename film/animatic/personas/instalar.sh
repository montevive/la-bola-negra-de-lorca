#!/usr/bin/env bash
# Installs MPFB2 (MakeHuman for Blender) and the asset packs the character models use. Usage: personas/instalar.sh
# Downloads are kept in personas/cache/ (outside git); the packs are unpacked where MPFB looks for them.
set -euo pipefail
cd "$(dirname "$0")"
BLENDER=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
DATOS="$HOME/Library/Application Support/Blender/5.2/extensions/.user/blender_org/mpfb/data"
PACKS=(makehuman_system_assets/makehuman_system_assets_cc0 dress03/dress03_cc-by suits01/suits01_cc0
       hair01/hair01_cc0 hair02/hair02_ccby shoes01/shoes01_cc0)

"$BLENDER" --online-mode --command extension install --sync --enable blender_org.mpfb
mkdir -p cache "$DATOS"
for pack in "${PACKS[@]}"; do
  zip="cache/$(basename "$pack").zip"
  if [ ! -s "$zip" ]; then
    curl -fL --retry 3 -o "$zip.tmp" "https://files.makehumancommunity.org/asset_packs/$pack.zip"
    mv "$zip.tmp" "$zip"
  fi
  unzip -oq "$zip" -d "$DATOS"
done
"$BLENDER" -b --python-exit-code 1 --python comprobar_mpfb.py
