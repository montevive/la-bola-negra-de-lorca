"""Marks on the labeled copy the shots that change in the director's latest review (2026-12-17, timecode sheet):
a red frame and a red tag at the bottom right saying what changes (the shot label is at the top left).
Usage (from the I-1 v3 data folder): uv run --with pillow python marcar_nuevos.py <rotulado.mp4> <salida.mp4>
"""
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).resolve().parent
# montar.py: in final/ or, in the published copy, in editing/
sys.path.insert(0, str(AQUI.parent if (AQUI.parent / 'montar.py').is_file() else AQUI.parent / 'editing'))
from montar import cargar, linea_de_tiempo  # noqa: E402

NUEVOS = {
    37: 'NUEVO · campanilla retrasada 3,1 s (Carlos reacciona a 3,85 s)',
    40: 'NUEVO · recortado hasta +02:23',
    54: 'NUEVO · sonido: sin el acorde de piano',
    61: 'NUEVO · recortado hasta +04:16',
    63: 'NUEVO · toma nueva 1080p (la mesa ya no se transforma); empieza en +01:05',
}
entrada, salida = sys.argv[1:3]
planos = {p['n']: p for p in linea_de_tiempo(cargar(Path('planos.json'))) if not p.get('fuera')}


def fuente(tam):
    for f in ('/System/Library/Fonts/Supplemental/Arial Bold.ttf', '/System/Library/Fonts/Helvetica.ttc'):
        try:
            return ImageFont.truetype(f, tam)
        except OSError:
            pass
    return ImageFont.load_default()


with tempfile.TemporaryDirectory() as tmp:
    entradas, filtro, prev = ['-i', entrada], '', '0:v'
    f = fuente(40)
    for k, (n, txt) in enumerate(sorted(NUEVOS.items())):
        p = planos[n]
        a, b = round(p['nuevo_inicio'], 3), round(p['nuevo_inicio'] + p['dur'], 3)
        caja = ImageDraw.Draw(Image.new('RGB', (1, 1))).textbbox((0, 0), txt, font=f)
        w, h = caja[2] + 40, caja[3] + 28
        im = Image.new('RGBA', (w, h), (210, 20, 20, 235))
        ImageDraw.Draw(im).text((20, 12), txt, font=f, fill='white')
        png = Path(tmp) / f'{k}.png'
        im.save(png)
        entradas += ['-i', str(png)]
        en = f"enable='between(t,{a},{b})'"
        filtro += (f'[{prev}]drawbox=x=0:y=0:w=iw:h=ih:color=red@0.9:t=14:{en}[b{k}];'
                   f'[b{k}][{k + 1}:v]overlay=x=W-w-30:y=H-h-30:{en}[v{k}];')
        prev = f'v{k}'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *entradas, '-filter_complex', filtro.rstrip(';'), '-map', f'[{prev}]',
                    '-map', '0:a', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'copy', salida],
                   check=True)
print('ok', salida, ', '.join(f'P{n}' for n in sorted(NUEVOS)))
