"""Labels a hand-made edit from its cut list (like rotular.py, but without planos.json)."""
import subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

entrada, salida, cortes = sys.argv[1], sys.argv[2], sys.argv[3:]   # each cut: file:text
LIENZO, MARGEN = (620, 34), 12
fuente = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 21)
with tempfile.TemporaryDirectory() as tmp:
    lineas = []
    for i, c in enumerate(cortes):
        fichero, texto = c.split(":", 1)
        dur = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration",
                              "-of", "csv=p=0", fichero], capture_output=True, text=True).stdout.strip()
        caja = ImageDraw.Draw(Image.new("RGBA", (1, 1))).textbbox((0, 0), texto, font=fuente)
        img = Image.new("RGBA", LIENZO, (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        d.rectangle((0, 0, min(caja[2] + 16, LIENZO[0] - 1), LIENZO[1] - 1), fill=(0, 0, 0, 160))
        d.text((8, 5), texto, font=fuente, fill=(255, 255, 255, 255))
        img.save(f"{tmp}/{i:02d}.png")
        lineas.append(f"file '{tmp}/{i:02d}.png'\nduration {dur}\n")
    lineas.append(f"file '{tmp}/{len(cortes) - 1:02d}.png'\n")
    Path(tmp, "lista.txt").write_text("".join(lineas))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{tmp}/lista.txt",
                    "-vf", "fps=24,format=rgba", "-c:v", "qtrle", f"{tmp}/r.mov"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", entrada, "-i", f"{tmp}/r.mov", "-filter_complex",
                    f"[0:v][1:v]overlay={MARGEN}:{MARGEN}:eof_action=pass[v]", "-map", "[v]", "-map", "0:a",
                    "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "copy", salida], check=True)
print(salida)
