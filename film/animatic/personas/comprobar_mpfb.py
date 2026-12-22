"""Checks that MPFB loads without a UI and finds every asset that generar.py uses."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from generar import RECURSOS, mpfb  # noqa: E402

AssetService = mpfb("services.assetservice", "AssetService")
faltan = [f"{sub}/{archivo}" for sub, archivo in RECURSOS if not AssetService.find_asset_absolute_path(archivo, asset_subdir=sub)]
if faltan:
    print("faltan recursos de MPFB:\n  " + "\n  ".join(faltan))
    sys.exit(1)
print(f"MPFB listo: {len(RECURSOS)} recursos encontrados")
