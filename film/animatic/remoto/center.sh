#!/usr/bin/env bash
# Runs an animatic command on the GPU machine (GPU 0 only, bounded memory) and brings back what it produces.
# Usage: remoto/center.sh I-3 --eevee --personas     (new voices must already be in voces/labios/: compute them
#      first on the Mac with ./animatica.sh planos I-3 --personas, which uses Whisper on the GPU machine)
# The machine is the one in ANIMATICA_HOST, over ssh.
set -euo pipefail
cd "$(dirname "$0")/.."
HOST=${ANIMATICA_HOST:?falta ANIMATICA_HOST: el nombre ssh de la máquina con GPU}; DEST=lorca-animatica
OBRA=../../obra_final.md; [ -f "$OBRA" ] || OBRA=../../play/obra_final.md   # in the published copy it is in play/
uv run python remoto.py comprobar
if ssh "$HOST" 'pgrep -f "python [a]nimatica.py" >/dev/null'; then   # two renders at once clobber each other's shot cache
  echo "ya hay un render de la animática en marcha en $HOST: espera a que acabe" >&2; exit 3
fi
rsync -a --delete --exclude salida/ --exclude planos/ --exclude assets/cache/ --exclude personas/cache/ \
      --exclude personas/retratos/ --exclude '*.blend1' --exclude __pycache__/ ./ "$HOST:$DEST/"
rsync -a "$OBRA" "$HOST:$DEST/obra_final.md"
ssh "$HOST" "cd $DEST && export PATH=\$HOME/.local/bin:\$PATH BLENDER=\$HOME/apps/blender/blender \
  ANIMATICA_OBRA=\$HOME/$DEST/obra_final.md CUDA_VISIBLE_DEVICES=0 && \
  timeout 6h systemd-run --user --scope -q -p MemoryMax=56G ./animatica.sh $*"
mkdir -p salida planos
rsync -a "$HOST:$DEST/salida/*.mp4" salida/ || true
rsync -a "$HOST:$DEST/planos/" planos/ || true
