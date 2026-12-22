#!/bin/bash
# Sound chain of I-1 v3 after changing shots (2026-12-17). Run from the sound working folder
# (I-1-v3/sonido-trabajo).
# The chain needs the takes and the audio, which are not published.
set -e
D=$PWD; F=$D/../..
AQUI=$(cd "$(dirname "$0")" && pwd)
P=$AQUI/../../../../../../.claude/skills/escena-seedance/scripts/palabras.py
[ -f "$P" ] || P=$AQUI/../review/palabras.py   # in the published copy
# Each sibling script: in the source tree, in its own folder; in the published copy, next to this one
busca() { if [ -f "$AQUI/$1" ]; then echo "$AQUI/$1"; else echo "$AQUI/${1##*/}"; fi; }
VAD=$(busca ../../I-3-v2/sonido-vad.py); SONIDO=$(busca ../sonido.py); MEZCLAR=$(busca ../../mezclar_sonido.py)
MARCAR=$(busca ../marcar_nuevos.py); MINUTAJE=$(busca ../minutaje.py)
# The labeler and the animatic, located from this script's location: in the published copy, ../editing and ../animatic
ROTULAR=$AQUI/../../rotular_1080.py; ANIMATICA=$AQUI/../../../animatica
[ -f "$ROTULAR" ] || ROTULAR=$AQUI/../editing/rotular_1080.py
[ -d "$ANIMATICA" ] || ANIMATICA=$AQUI/../animatic
V="$D/sep/$(ls $D/sep | grep '(vocals)')"
cd $F
uv run -q --with faster-whisper --with numpy python "$VAD" voz "$V" $D/vad-voz.json
uv run -q --with faster-whisper --with numpy python "$VAD" foley $D/mmaudio $D/vad-foley.json
uv run -q --with faster-whisper --with numpy python $P "$V" 2>/dev/null > $D/whisper.txt
# Effects Whisper pass: only the cuts that change; the rest is kept
uv run -q --with faster-whisper --with numpy python $P $D/mmaudio/P63.wav 2>/dev/null > $D/whisper-efectos-nuevos.txt
python3 - "$D" <<'PY'
import sys,re,os
d=sys.argv[1]
def secs(t):
    out={}; cur=None
    for l in t.splitlines():
        if l.startswith('=='): cur=os.path.basename(l.split()[-1]); out[cur]=[l]
        elif cur: out[cur].append(l)
    return out
a=secs(open(f'{d}/whisper-efectos.txt').read()); a.update(secs(open(f'{d}/whisper-efectos-nuevos.txt').read()))
open(f'{d}/whisper-efectos.txt','w').write('\n'.join('\n'.join(v) for v in a.values())+'\n')
PY
cd I-1-v3
uv run -q --with numpy --with soundfile --with pyloudnorm python "$SONIDO" $D 2>&1 | tail -4 | cut -c1-300
uv run -q --no-project --with numpy --with soundfile --with pyloudnorm --with scipy python "$MEZCLAR" $D/voz-limpia.wav sonido-cortes.txt $D/mmaudio-limpio $D/ambiente.wav sonido.wav 2>&1 | tail -1
ffmpeg -nostats -i sonido.wav -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I:|Peak:)"
cd ..
ffmpeg -v error -y -i I-1-v3/I-1-v3.mp4 -i I-1-v3/sonido.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest I-1-v3/I-1-v3-sonido.mp4
uv run -q --with pillow python "$ROTULAR" I-1-v3 I-1-v3/I-1-v3-sonido.mp4 "$ANIMATICA/salida/revision/I-1-v3-sonido-rotulado.mp4" I-1-v3/tabla-rotulos.json 2>&1 | tail -1
uv run -q --with faster-whisper --with numpy python $P I-1-v3/I-1-v3-sonido.mp4 2>/dev/null > I-1-v3/whisper-montaje.txt
cd I-1-v3; R=$ANIMATICA/salida/revision
uv run -q --with pillow python "$MARCAR" "$R/I-1-v3-sonido-rotulado.mp4" "$R/I-1-v3-sonido-rotulado-nuevos.mp4"
T=$D/minutaje-tmp; rm -rf $T
uv run -q --with pillow --with openpyxl python "$MINUTAJE" "$R/I-1-v3-sonido-rotulado-nuevos.mp4" "$R/I-1-v3-sonido-minutaje.mp4" "$R/I-1-v3-revision-minutaje.xlsx" $T
rm -rf $T
echo FIN
