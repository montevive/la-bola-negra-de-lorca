"""Timecode sheet of I-1 v3 for the director to indicate trims (2026-12-08): on the labeled copy with the new
shots marked, at the bottom left of every frame, «MM:SS:FF  P22 +03:12» (24 fps): timecode in the edit and time
within the shot. Also an xlsx sheet with one shot per row (in, out, camera, lines, whether it is new) and a
feedback column.
Usage (from the I-1 v3 data folder): uv run --with pillow --with openpyxl python minutaje.py <vídeo> <salida.mp4> <salida.xlsx> <tmp>
"""
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).resolve().parent
# montar.py: in final/ or, in the published copy, in editing/
sys.path.insert(0, str(AQUI.parent if (AQUI.parent / 'montar.py').is_file() else AQUI.parent / 'editing'))
from montar import ANIMATICA, cargar, linea_de_tiempo  # noqa: E402
import ast  # noqa: E402

# the table of new shots, read from marcar_nuevos.py without running it
_src = Path(__file__).with_name('marcar_nuevos.py').read_text()
NUEVOS = ast.literal_eval('{' + _src.split('NUEVOS = {', 1)[1].split('\n}\n', 1)[0] + '\n}')

base, out, hoja, tmp = sys.argv[1:5]
tmp = Path(tmp)
(tmp / 'tc').mkdir(parents=True, exist_ok=True)
FPS = 24
pl = [p for p in linea_de_tiempo(cargar(Path('planos.json'))) if not p.get('fuera')]
planos = [(f"P{p['n']}", round(p['nuevo_inicio'] * FPS), p) for p in pl]
total = int(subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries',
                            'stream=nb_read_packets', '-of', 'csv=p=0', base], capture_output=True, text=True).stdout)


def tc(n):
    return f"{n // (60 * FPS):02d}:{(n // FPS) % 60:02d}:{n % FPS:02d}"


def dentro(n):
    i = max(j for j, x in enumerate(planos) if x[1] <= n)
    d = n - planos[i][1]
    return planos[i][0], f"+{d // FPS:02d}:{d % FPS:02d}"


F = '/System/Library/Fonts/Supplemental/'
ftc = ImageFont.truetype(F + 'Courier New Bold.ttf', 46)
f2 = ImageFont.truetype(F + 'Courier New Bold.ttf', 38)
W, H = 700, 60
for n in range(total):
    p, dp = dentro(n)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    t1, t2 = tc(n), f"  {p} {dp}"
    w1, w2 = dr.textlength(t1, font=ftc), dr.textlength(t2, font=f2)
    dr.rectangle([0, 0, 32 + w1 + w2, H], fill=(0, 0, 0, 255))
    dr.text((16, 6), t1, font=ftc, fill=(255, 230, 120, 255))
    dr.text((16 + w1, 12), t2, font=f2, fill=(255, 255, 255, 255))
    im.save(tmp / 'tc' / f'{n:05d}.png', compress_level=1)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', base, '-framerate', str(FPS), '-i', str(tmp / 'tc' / '%05d.png'),
                '-filter_complex', f"[0:v]fps=24[b];[1:v]format=rgba[t];[b][t]overlay=30:1080-{H}-30:format=auto[v]",
                '-map', '[v]', '-map', '0:a', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-c:a', 'copy',
                '-frames:v', str(total), out], check=True)
print('ok', out, total, 'fotogramas')

from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side  # noqa: E402

wb = Workbook()
ws = wb.active
ws.title = 'I-1 v3'
A = lambda **k: Font(name='Arial', **k)  # noqa: E731
ws['A1'] = 'La bola negra de Lorca · I-1 v3 · revisión con minutaje (2026-12-17)'
ws['A1'].font = A(bold=True, size=14)
ws['A2'] = (f'Vídeo: {ANIMATICA.name}/salida/revision/{Path(out).name}. Abajo a la izquierda: minutaje MM:SS:FF a 24 fps '
            '(FF de 00 a 23) y el plano con su tiempo dentro (+SS:FF). Los planos nuevos llevan marco rojo.')
ws['A3'] = ('Rellenar solo Feedback (amarilla). Ejemplos: «Cortar desde +02:05», «Hasta +03:17», '
            '«Quitar de 01:12:04 a 01:13:10» u «OK».')
for c in ('A2', 'A3'):
    ws[c].font = A(italic=True, size=10, color='555555')
cab = ['Nº', 'Plano', 'Entra', 'Sale', 'Duración (s:ff)', 'Cámara', 'Réplicas', 'Cambio en esta ronda', 'Feedback']
h = 5
borde = Border(*(Side(style='thin', color='BBBBBB'),) * 4)
for j, x in enumerate(cab, 1):
    c = ws.cell(h, j, x)
    c.font = A(bold=True, color='FFFFFF')
    c.fill = PatternFill('solid', fgColor='333333')
    c.alignment = Alignment(vertical='center', wrap_text=True)
am = PatternFill('solid', fgColor='FFF2A8')
rojo = PatternFill('solid', fgColor='F8D0D0')
for i, (nom, a, p) in enumerate(planos):
    b = planos[i + 1][1] if i + 1 < len(planos) else total
    d = b - a
    rep = ' / '.join(f"{r['personaje']}: {r['texto']}" for r in p.get('replicas', []))
    nuevo = NUEVOS.get(p['n'], '').replace('NUEVO · ', '')
    fila = [i + 1, nom, tc(a), tc(b - 1), f"{d // 24:02d}:{d % 24:02d}", p.get('camara', ''), rep, nuevo, None]
    for j, x in enumerate(fila, 1):
        c = ws.cell(h + 1 + i, j, x)
        c.font = A(size=10)
        c.border = borde
        c.alignment = Alignment(vertical='top', wrap_text=j in (7, 8, 9))
        if nuevo and j <= 8:
            c.fill = rojo
    ws.cell(h + 1 + i, 9).fill = am
for col, w in zip('ABCDEFGHI', [5, 7, 10, 10, 13, 15, 60, 34, 50]):
    ws.column_dimensions[col].width = w
ws.freeze_panes = ws.cell(h + 1, 3)
wb.save(hoja)
print('ok', hoja, len(planos), 'planos')
