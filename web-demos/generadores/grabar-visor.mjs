// Records the 3D viewer of a demo in headless Chrome: src/scripts/pruebas/ as it is, without building the site.
// The capturar-<demo>.mjs scripts use it for the waiting picture and for the video that people without WebGL see.
// That viewer is part of the page and is not in this repository.
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { extname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';

const WEB = fileURLToPath(new URL('../../', import.meta.url));
const TIPOS = { '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json' };
const pagina = modulo => `<!doctype html><meta charset="utf-8"><style>body{margin:0}#caja{position:relative;width:640px;height:360px}canvas{position:absolute;inset:0;width:100%;height:100%}</style>
<div id="caja"></div>
<script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js","three/addons/":"/node_modules/three/examples/jsm/"}}</script>
<script type="module">${modulo}</script>`;

/**
 * Opens a page with a `#caja` of 640 × 360 and runs `modulo` in it, which asks for the files of the `datos` folder
 * at /datos/ and ends by setting `window.listo = true`. Calls fn({ pagina, foto, video }) and closes everything:
 * foto(nombre) saves a PNG of 1280 × 720 in `datos`; video(nombre, total, poner), an MP4 of `total` frames, with
 * poner(i) before each one.
 */
export async function grabarVisor({ datos, modulo, fps = 24 }, fn) {
  const servidor = createServer((pet, res) => {
    const ruta = normalize(decodeURIComponent(new URL(pet.url, 'http://x').pathname));
    if (ruta === '/') return res.writeHead(200, { 'Content-Type': 'text/html' }).end(pagina(modulo));
    const f = ruta.startsWith('/datos/') ? join(datos, ruta.slice(7)) : join(WEB, ruta);
    if (!/^\/(datos|src|node_modules)\//.test(ruta) || !existsSync(f)) return res.writeHead(404).end();
    res.writeHead(200, { 'Content-Type': TIPOS[extname(f)] ?? 'application/octet-stream' }).end(readFileSync(f));
  });
  servidor.listen(0, '127.0.0.1');
  await once(servidor, 'listening');
  const navegador = await chromium.launch({ channel: 'chrome', headless: true });
  try {
    // At twice the size: the picture comes out at 1280 × 720, and the video, scaled down, without jagged edges.
    const p = await navegador.newPage({ viewport: { width: 640, height: 360 }, deviceScaleFactor: 2 });
    p.on('pageerror', e => { throw e; });
    await p.goto(`http://127.0.0.1:${servidor.address().port}/`);
    await p.waitForFunction('window.listo');
    const foto = async nombre => writeFileSync(join(datos, nombre), await p.screenshot());
    const video = async (nombre, total, poner) => {
      const ffmpeg = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-',
        '-vf', 'scale=640:360:flags=lanczos', '-c:v', 'libx264', '-preset', 'slow', '-crf', '21', '-pix_fmt', 'yuv420p',
        '-map_metadata', '-1', '-fflags', '+bitexact', '-flags:v', '+bitexact', '-movflags', '+faststart', join(datos, nombre)],
      { stdio: ['pipe', 'inherit', 'inherit'] });
      const fin = once(ffmpeg, 'exit');
      for (let i = 0; i < total; i++) {
        await poner(i);
        if (!ffmpeg.stdin.write(await p.screenshot({ type: 'jpeg', quality: 95 }))) await once(ffmpeg.stdin, 'drain');
      }
      ffmpeg.stdin.end();
      const [codigo] = await fin;
      if (codigo) throw new Error(`ffmpeg ha terminado con ${codigo}`);
    };
    await fn({ pagina: p, foto, video });
  } finally {
    await navegador.close();
    servidor.close();
  }
}
