// The demos of the page "What we learned", in the order of the page, and their gates.
//
// A gate is a switch of the site's build: when it is off (closed), the demo is left out or built in part. This
// repository has no list of gates, and generadores/generar.py treats them all as open.

// The models that made what the demos show. They come from the job logs of each scene, which are not published
// (the one of `pendulo`, made on a machine of ours, included), and from the credentials inside the original files.
// The voice of the animatic, from the program that asked for it: film/animatic/voces.py.
const SEEDANCE = { modelo: 'Seedance 2.5', empresa: 'ByteDance' }, SEED_AUDIO = { modelo: 'Seed Audio', empresa: 'ByteDance' };
const WAN = { modelo: 'Wan 2.2 Animate', empresa: 'Alibaba' }, LTX = { modelo: 'LTX-2.3', empresa: 'Lightricks' };
const GPT_IMAGE = { modelo: 'GPT Image 2', empresa: 'OpenAI' }, GPT_IMAGE_25 = { modelo: 'GPT Image 2.5', empresa: 'OpenAI' };
const NANO_BANANA_PRO = { modelo: 'Nano Banana Pro', empresa: 'Google' };
const MMAUDIO = { modelo: 'MMAudio' };             // its label goes without a company
const con = (que, ...modelos) => modelos.map(m => ({ que, ...m }));
const en = (donde, generado) => generado.map(g => ({ ...g, donde }));
const tras = (puertas, generado) => generado.map(g => ({ ...g, puertas }));

/**
 * `codigo` (code) and `prompt` are paths in the public repository; `n`, the order of the design (visitors see
 * another number: the place among the visible ones); `fondo`, the box around the interface: 'papel' (paper) if it
 * shows data or drawn plans, 'sala' (screening room) if it shows pictures or sound. `modo` is 'vivo' (live) or
 * 'grabado' (recorded).
 *
 * `generado`: `[{ que: 'imagen' | 'video' | 'voz' | 'sonido', modelo, empresa }]`, the models that made what the
 * demo shows (picture, video, voice or sound). The label of the card (rotulos.mjs) and the mark inside the files
 * (generadores/procedencia.py) come from here. Empty if it shows nothing made by one; `null` while it is not
 * known, and then the demo cannot have a module. `despacho` shows a whole scene: it has the models of the takes,
 * of the frames they start from, of the voices and of the sound of the film: MMAudio, and Seedance for the little
 * bell, which comes from the take itself.
 *
 * `puertas`, in a model: the gates that have to be on for its part to come out. If they are not, the label does not
 * name it. Today, the sound of the film in `despacho`, which is silent when either of the two is off
 * (generadores/despacho.py).
 *
 * If a demo shows something generated and something of ours at once, `donde` (`{ es, en }`) says for each model
 * which part is generated, and `nuestro` (`{ es, en }`) is the sentence that says which part is not. In Spanish,
 * `donde` is a feminine singular ("La toma").
 *
 * `cuentaRespuesta`: people play it, and its "What happened" gives the answer away. The card folds that text, and
 * the page opens it once they have answered (`error`, at the end of the round).
 */
export const PRUEBAS = [
  { id: 'dias', n: 1, parte: 1, modo: 'grabado', fondo: 'papel', spoiler: false, generado: [], codigo: 'agent/agente_lorca/jornada.py', prompt: 'agent/agente_lorca/plantillas/sistema.md' },
  { id: 'versiones', n: 2, parte: 1, modo: 'vivo', fondo: 'papel', spoiler: true, generado: [], codigo: 'web-demos/diferencias.mjs' },
  { id: 'ejecuciones', n: 3, parte: 1, modo: 'grabado', fondo: 'papel', spoiler: false, generado: [], codigo: 'simulations/README.md' },
  { id: 'azar', n: 4, parte: 1, modo: 'vivo', fondo: 'papel', spoiler: false, generado: [], codigo: 'web-demos/circunstancias.mjs' },
  { id: 'despacho', n: 5, parte: 2, modo: 'vivo', fondo: 'sala', spoiler: false, codigo: 'web-demos/generadores/hornear.py',
    generado: [...en({ es: 'La película', en: 'The film' }, [...con('video', SEEDANCE, WAN), ...con('imagen', GPT_IMAGE_25, NANO_BANANA_PRO)]), ...tras(['escucha', 'mmaudio'], con('sonido', MMAUDIO, SEEDANCE)), ...con('voz', SEED_AUDIO, SEEDANCE)],
    nuestro: { es: 'La maqueta en 3D, no.', en: 'The 3D set is not.' } },
  { id: 'rodear', n: 6, parte: 2, modo: 'vivo', fondo: 'papel', spoiler: false, generado: [], codigo: 'web-demos/navegacion.mjs' },
  { id: 'bola', n: 7, parte: 2, modo: 'grabado', fondo: 'sala', spoiler: true, codigo: 'film/review/ball-simulation/escena.py',
    generado: en({ es: 'La toma', en: 'The take' }, con('video', SEEDANCE)),
    nuestro: { es: 'La simulación en 3D, no.', en: 'The 3D simulation is not.' } },
  { id: 'salto', n: 8, parte: 2, modo: 'vivo', fondo: 'sala', spoiler: false, generado: con('video', SEEDANCE), codigo: 'web-demos/saltos.mjs' },
  { id: 'resta', n: 9, parte: 2, modo: 'vivo', fondo: 'sala', spoiler: false, generado: con('imagen', GPT_IMAGE), codigo: 'web-demos/resta.mjs' },
  { id: 'eje', n: 10, parte: 2, modo: 'vivo', fondo: 'papel', spoiler: false, generado: [], codigo: 'web-demos/proyeccion.mjs' },
  { id: 'error', n: 11, parte: 2, modo: 'vivo', fondo: 'sala', spoiler: false, cuentaRespuesta: true, generado: [...con('video', SEEDANCE), ...con('imagen', NANO_BANANA_PRO)], codigo: 'film/review/README.md' },
  { id: 'lupa', n: 12, parte: 2, modo: 'grabado', fondo: 'sala', spoiler: false, generado: con('video', SEEDANCE), codigo: 'film/editing/README.md' },
  { id: 'copia', n: 13, parte: 2, modo: 'grabado', fondo: 'sala', spoiler: false, generado: con('imagen', GPT_IMAGE), codigo: 'web-demos/generadores/copia.py' },
  { id: 'pendulo', n: 14, parte: 2, modo: 'grabado', fondo: 'sala', spoiler: false, generado: con('video', LTX), codigo: 'web-demos/generadores/pendulo.py' },
  // The sound that came with the takes is by Seedance; the effects, the ambience and the clock of the last shot, by MMAudio.
  { id: 'mezcla', n: 15, parte: 2, modo: 'vivo', fondo: 'sala', spoiler: false, generado: [...con('voz', SEEDANCE), ...con('sonido', SEEDANCE, MMAUDIO)], codigo: 'film/sound/mezclar_sonido.py' },
  // Seedance, because the piano of the take itself was added to one of the fixed effects.
  { id: 'fantasma', n: 16, parte: 2, modo: 'grabado', fondo: 'sala', spoiler: false, generado: con('sonido', MMAUDIO, SEEDANCE), codigo: 'film/sound/README.md' },
  { id: 'espacio', n: 17, parte: 2, modo: 'grabado', fondo: 'sala', spoiler: false, codigo: 'film/review/vggt_run.py',
    generado: en({ es: 'La pareja de fotogramas', en: 'The two frames' }, [...con('imagen', NANO_BANANA_PRO), ...con('video', SEEDANCE)]),
    nuestro: { es: 'La planta la hemos dibujado nosotros. La nube de puntos la calcula VGGT.', en: 'We drew the floor plan. VGGT computes the point cloud.' } },
  // The sheets, and the frames the takes start from, by Nano Banana Pro; the takes, by Seedance, except the one of Carlos that
  // stayed in the film, by Wan.
  { id: 'hojas', n: 18, parte: 2, modo: 'grabado', fondo: 'sala', spoiler: false, cuentaRespuesta: true, generado: [...con('imagen', NANO_BANANA_PRO), ...con('video', SEEDANCE, WAN)], codigo: 'web-demos/generadores/hojas.py', prompt: 'film/prompts/README.md' },
  { id: 'caras', n: 19, parte: 2, modo: 'grabado', fondo: 'sala', spoiler: false, cuentaRespuesta: true, generado: con('video', SEEDANCE), codigo: 'film/review/identidad.py' },
];

/** The four gates the page checks. `fragmento_eeuu` is about Lorca's own sheets and changes nothing here. */
export const PUERTAS = ['escucha', 'mmaudio', 'no_comercial', 'proveedores'];

// What happens to each demo when one of its gates is off. The worst one wins. 'completa' (complete) removes
// nothing that the card announces, but it changes the files: the demo has to be generated again. No gate changes
// the demos that are not in this list.
const SI_CIERRA = {
  versiones: { fragmento_eeuu: 'completa' }, // without Lorca's two pieces
  despacho: { proveedores: 'fuera', escucha: 'parcial', mmaudio: 'completa' }, // without sound; with the voices and a silent film
  bola: { proveedores: 'fuera' },
  salto: { proveedores: 'fuera' },
  resta: { proveedores: 'fuera' },
  error: { proveedores: 'fuera' },
  lupa: { proveedores: 'fuera' },
  copia: { proveedores: 'fuera' },
  pendulo: { proveedores: 'fuera' },
  mezcla: { proveedores: 'fuera', escucha: 'fuera', mmaudio: 'parcial' }, // without effects or ambience
  fantasma: { proveedores: 'fuera', escucha: 'parcial', mmaudio: 'fuera' }, // not heard, but the spectrograms stay
  espacio: { proveedores: 'fuera', no_comercial: 'fuera' },
  hojas: { proveedores: 'fuera' },
  caras: { proveedores: 'fuera', no_comercial: 'fuera' },
};

// What was made with weights under a non-commercial license, and its gates.
const PESOS_NO_COMERCIALES = {
  despacho: ['mmaudio', 'escucha'],                // the sound track of the film
  mezcla: ['mmaudio'],
  fantasma: ['mmaudio'],                           // also when it is not heard: the spectrograms are of those sounds
  espacio: ['no_comercial'],
  caras: ['no_comercial'],
};

/** The gates that change a demo. */
export const puertasDe = id => Object.keys(SI_CIERRA[id] ?? {});

/** 'completa' (complete), 'parcial' (partial) or 'fuera' (out). A gate missing from `puertas` counts as off. */
export function estadoPrueba(id, puertas = {}) {
  if (!PRUEBAS.some(p => p.id === id)) throw new Error(`no hay ninguna prueba «${id}»`);
  const efectos = Object.entries(SI_CIERRA[id] ?? {}).filter(([puerta]) => puertas[puerta] !== true).map(([, e]) => e);
  if (efectos.includes('fuera')) return 'fuera';
  return efectos.includes('parcial') ? 'parcial' : 'completa';
}

/** Whether the demo shows or plays something made with those weights: then the card says its `licencia`. */
export const conPesosNoComerciales = (id, puertas = {}) => estadoPrueba(id, puertas) !== 'fuera'
  && Boolean(PESOS_NO_COMERCIALES[id]?.every(p => puertas[p] === true));

/** The ones that are built, in order. */
export const visibles = (puertas = {}) => PRUEBAS.filter(p => estadoPrueba(p.id, puertas) !== 'fuera');
