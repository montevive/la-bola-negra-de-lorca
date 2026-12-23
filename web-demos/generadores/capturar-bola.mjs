// Records the whole simulation from the page's own viewer, from the camera of the shot (movimiento.mp4), for those
// without WebGL, and the waiting picture (espera.png). Called by bola.py: node capturar-bola.mjs <folder>
// The viewer (/src/scripts/) is part of the page and is not in this repository: without it, this does not run.
import { grabarVisor } from './grabar-visor.mjs';

const modulo = `
import { crearEscena } from '/src/scripts/pruebas/comun/escena3d.js';
import { montarSimulacion } from '/src/scripts/pruebas/bola/simulacion.js';
import { instantes } from '/src/lib/pruebas/caida.mjs';
const caja = document.getElementById('caja'), datos = await (await fetch('/datos/datos.json')).json();
const vista = crearEscena(caja, { alPintar: () => { s.enfocar(s.camaras.plano, caja.clientHeight); return s.camaras.plano; } });
const s = montarSimulacion(vista.escena, datos, instantes(datos));
window.poner = f => { s.poner(f); vista.pintar(); return new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(ok))); };
window.total = datos.mesa.length;
window.listo = true;
`;

await grabarVisor({ datos: process.argv[2], modulo }, async ({ pagina, foto, video }) => {
  const poner = f => pagina.evaluate(n => window.poner(n), f);
  await poner(1);
  await foto('espera.png');
  await video('movimiento.mp4', await pagina.evaluate(() => window.total), i => poner(i + 1));
});
