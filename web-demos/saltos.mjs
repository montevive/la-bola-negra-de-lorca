// The jump detector: it compares each frame with the one before and reports abrupt changes.
//
// The difference between two frames is the mean, pixel by pixel, of the change in gray (from 0 to 255). There is a
// jump where it goes over FACTOR times the median of the whole take and also over SUELO (the floor): without it,
// in an almost still take any tremor would count. It finds sudden changes, not mistakes: a cut or a fast movement
// also gives a peak.

export const FACTOR = 4;
export const SUELO = 2.5;        // gray levels

/** From RGBA (what getImageData gives) to one byte of gray per pixel. */
export function aGris(rgba) {
  const gris = new Uint8Array(rgba.length / 4);
  for (let p = 0; p < gris.length; p++) gris[p] = Math.round(0.299 * rgba[4 * p] + 0.587 * rgba[4 * p + 1] + 0.114 * rgba[4 * p + 2]);
  return gris;
}

/** Mean difference between each frame and the one before. The first one belongs to the second frame. */
export function diferencias(grises) {
  return grises.slice(1).map((gris, k) => {
    const anterior = grises[k];
    let suma = 0;
    for (let p = 0; p < gris.length; p++) suma += Math.abs(gris[p] - anterior[p]);
    return suma / gris.length;
  });
}

export function mediana(valores) {
  if (!valores.length) return 0;
  const v = [...valores].sort((a, b) => a - b), medio = v.length >> 1;
  return v.length % 2 ? v[medio] : (v[medio - 1] + v[medio]) / 2;
}

/** What has to be exceeded to count as a jump. */
export const umbral = (difs, { factor = FACTOR, suelo = SUELO } = {}) => Math.max(factor * mediana(difs), suelo);

/** [{ i, valor }]: `i` is the frame that arrives, counting from 0. In a take at 24 frames per second, the second is
 * i / 24. */
export function picos(difs, opciones) {
  const u = umbral(difs, opciones);
  return difs.flatMap((valor, k) => (valor > u ? [{ i: k + 1, valor }] : []));
}

const ALTURA = 1.5;              // levels that a jump may vary between the original video and the sheets

/**
 * Is what the page measured valid? `original`: { mediana, picos }, from the video before it was compressed again.
 * The same jumps have to show up, at the same height, and the median can only have gone up, by less than the
 * floor: that is what compression adds. Browsers that alter what is read from a canvas, to prevent tracking, give
 * noise or a flat color.
 */
export function coincide(difs, original) {
  const vistos = picos(difs), ruido = mediana(difs) - original.mediana;
  return ruido >= 0 && ruido < SUELO && vistos.length === original.picos.length
    && vistos.every(({ i, valor }, n) => i === original.picos[n].i && Math.abs(valor - original.picos[n].valor) <= ALTURA);
}
