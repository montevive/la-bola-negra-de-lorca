// Records from the page's own viewer what people without WebGL see (movimiento.mp4) and the waiting picture
// (espera.png), so that they are the same scene they stand in for, with the same light. Called by despacho.py:
// node capturar-despacho.mjs <folder>
// The viewer (/src/scripts/) is part of the page and is not in this repository: without it, this does not run.
import { grabarVisor } from './grabar-visor.mjs';

const DESDE = 76.9, SEGUNDOS = 10, FPS = 24;       // the Father gets up, goes to the barometer and comes back
// On the page, plano(t) shows the camera of the edit, without moving, and arco(t, parte) the free camera, which
// moves slowly along an arc (parte: from 0 to 1).
const modulo = `
import { crearEscena } from '/src/scripts/pruebas/comun/escena3d.js';
import { bajarDecorado, montarDecorado } from '/src/scripts/pruebas/despacho/decorado.js';
let camara, libre = false;
const vista = crearEscena(document.getElementById('caja'), { alPintar: () => { if (!camara) return; d.mirarDesde(camara, libre); return camara; } });
const d = montarDecorado(vista.escena, await bajarDecorado('/datos/'));
const { planos } = await (await fetch('/datos/guion.json')).json();
vista.orbita.target.copy(d.centro).setY(0.9);
vista.orbita.enableDamping = false;
const imagen = () => new Promise(ok => { vista.pintar(); requestAnimationFrame(() => requestAnimationFrame(ok)); });
window.plano = t => { const p = planos.find(x => t < x.a1); camara = d.camaras[p.cam]; libre = false; d.poner(t); return imagen(); };
window.arco = (t, parte) => {
  const a = Math.PI / 4 + (parte - 0.5) * 0.7;
  vista.camara.position.set(d.centro.x + 6.5 * Math.sin(a), 4.4, d.centro.z + 6.5 * Math.cos(a));
  vista.orbita.update();
  camara = vista.camara; libre = true;
  d.senalar(planos.find(x => t < x.a1).cam); d.poner(t);
  return imagen();
};
window.listo = true;
`;

await grabarVisor({ datos: process.argv[2], modulo, fps: FPS }, async ({ pagina, foto, video }) => {
  await pagina.evaluate(() => window.plano(3.6));
  await foto('espera.png');
  const total = SEGUNDOS * FPS;
  await video('movimiento.mp4', total, i => pagina.evaluate(([t, parte]) => window.arco(t, parte), [DESDE + i / FPS, i / (total - 1)]));
});
