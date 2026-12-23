// Subtracting two pictures: which areas change by more than a threshold. The same criterion as restar.py, the
// script we used to compare the frames of the film.
//
// Both are blurred a little, so that noise does not count. The change of a pixel is the mean of the changes of its
// red, green and blue, from 0 to 255. What goes over the threshold is marked, the thinnest parts are removed, and
// each blob that is left is an area, unless it is too small. It says what changes, not whether it is wrong, and it
// does not line the pictures up: if one is shifted, almost everything changes.

const PASADAS = 3;

/**
 * Pillow's Gaussian blur, to the byte: three moving averages in a row, with a width that is not a whole number.
 * Returns what each pass needs: the whole pixels on each side, the weight of each one and the weight of the two at
 * the ends, in parts of 2^24. The rounding to 32 bits is Pillow's.
 */
function ventana(radio) {
  const f = Math.fround, varianza = f(f(radio * radio) / PASADAS);
  const entero = Math.floor((f(Math.sqrt(12 * varianza + 1)) - 1) / 2);
  const resto = f(f((2 * entero + 1) * (entero * (entero + 1) - 3 * varianza)) / f(6 * (varianza - (entero + 1) * (entero + 1))));
  const peso = Math.floor(f(2 ** 24 / f(f(entero + resto) * 2 + 1)));
  return { lado: entero, peso, extremo: Math.floor((2 ** 24 - (2 * entero + 1) * peso) / 2) };
}

/** A moving average by rows, from `de` to `a`. Outside the picture, the last pixel of the row goes on. */
function promediar(de, a, ancho, alto, { lado, peso, extremo }) {
  for (let y = 0; y < alto; y++) {
    const primero = y * ancho, ultimo = primero + ancho - 1;
    let suma = de[primero] * (lado + 1);
    for (let k = 1; k <= lado; k++) suma += de[Math.min(primero + k, ultimo)];
    for (let p = primero; p <= ultimo; p++) {
      const entra = de[p + lado < ultimo ? p + lado + 1 : ultimo];
      const antes = de[p - lado > primero ? p - lado - 1 : primero];
      a[p] = (suma * peso + (antes + entra) * extremo + 2 ** 23) >>> 24;
      suma += entra - de[p - lado > primero ? p - lado : primero];
    }
  }
}

function trasponer(de, a, ancho, alto) {
  for (let y = 0; y < alto; y++) for (let x = 0, p = y * ancho; x < ancho; x++, p++) a[x * alto + y] = de[p];
}

/** The change of each pixel between two RGBA pictures of the same size, from 0 to 255. */
export function mapaDeDiferencia(a, b, ancho, alto, radio = 3) {
  const total = ancho * alto, v = ventana(radio);
  let plano = new Uint8Array(total), otro = new Uint8Array(total);
  const pasar = (columnas, filas) => { for (let n = 0; n < PASADAS; n++) { promediar(plano, otro, columnas, filas, v); [plano, otro] = [otro, plano]; } };
  /** One color of a picture, blurred and laid out in columns: that makes the second half of the blur faster. */
  const desenfocar = (rgba, color) => {
    for (let p = 0; p < total; p++) plano[p] = rgba[4 * p + color];
    pasar(ancho, alto);
    trasponer(plano, otro, ancho, alto);
    [plano, otro] = [otro, plano];
    pasar(alto, ancho);
    return plano;
  };
  const sumas = new Uint16Array(total), deA = new Uint8Array(total);
  for (let color = 0; color < 3; color++) {
    deA.set(desenfocar(a, color));
    const deB = desenfocar(b, color);
    for (let p = 0; p < total; p++) sumas[p] += Math.abs(deA[p] - deB[p]);
  }
  const mapa = new Float32Array(total);
  trasponer(sumas, mapa, alto, ancho);
  for (let p = 0; p < total; p++) mapa[p] /= 3;
  return mapa;
}

/** One step of shrinking (or growing) what is marked, in a cross. Outside the picture nothing is marked. */
function encoger(de, ancho, alto) {
  const a = new Uint8Array(de.length);
  for (let y = 1; y < alto - 1; y++) for (let p = y * ancho + 1, fin = p + ancho - 2; p < fin; p++) a[p] = de[p] & de[p - 1] & de[p + 1] & de[p - ancho] & de[p + ancho];
  return a;
}
function crecer(de, ancho, alto) {
  const a = new Uint8Array(de);
  for (let y = 0, p = 0; y < alto; y++) for (let x = 0; x < ancho; x++, p++) {
    if (!de[p]) continue;
    if (x > 0) a[p - 1] = 1;
    if (x < ancho - 1) a[p + 1] = 1;
    if (y > 0) a[p - ancho] = 1;
    if (y < alto - 1) a[p + ancho] = 1;
  }
  return a;
}

/**
 * The areas of the map over `umbral`, from largest to smallest: their box (`x1` and `y1` are already outside) and
 * their pixels. Those that take up `minimo` of the picture or less do not count. `apertura`: how many times what
 * is marked is shrunk and then grown; once is enough to remove what is less than three pixels wide.
 */
export function zonas(mapa, ancho, alto, umbral, { minimo = 0.0003, apertura = 1 } = {}) {
  let marcados = new Uint8Array(mapa.length);
  for (let p = 0; p < mapa.length; p++) marcados[p] = mapa[p] > umbral ? 1 : 0;
  for (let n = 0; n < apertura; n++) marcados = encoger(marcados, ancho, alto);
  for (let n = 0; n < apertura; n++) marcados = crecer(marcados, ancho, alto);

  const lista = [], pendientes = new Int32Array(mapa.length);
  for (let inicio = 0; inicio < marcados.length; inicio++) {
    if (!marcados[inicio]) continue;
    let x0 = ancho, y0 = alto, x1 = 0, y1 = 0, area = 0, quedan = 1;
    pendientes[0] = inicio;
    marcados[inicio] = 0;
    const apuntar = p => { if (marcados[p]) { marcados[p] = 0; pendientes[quedan++] = p; } };
    while (quedan) {
      const p = pendientes[--quedan], x = p % ancho, y = (p - x) / ancho;
      area++;
      if (x < x0) x0 = x;
      if (x >= x1) x1 = x + 1;
      if (y < y0) y0 = y;
      if (y >= y1) y1 = y + 1;
      if (x > 0) apuntar(p - 1);
      if (x < ancho - 1) apuntar(p + 1);
      if (y > 0) apuntar(p - ancho);
      if (y < alto - 1) apuntar(p + ancho);
    }
    if (area > mapa.length * minimo) lista.push({ x0, y0, x1, y1, area });
  }
  return lista.sort((p, q) => q.area - p.area);
}

const HOLGURA = 3;               // pixels that each side of an area may vary
const PARTE = 0.2;               // and two areas in ten: one at the limit may split, merge or not show up

/**
 * Are they the same areas? `originales`: the boxes [x0, y0, x1, y1] found outside the browser with the same
 * pictures. Some browsers alter what is read from a canvas, to prevent tracking, and then nothing shows up, or
 * something else.
 */
export function coincide(vistas, originales) {
  const margen = PARTE * originales.length, cerca = (z, [x0, y0, x1, y1]) => [z.x0 - x0, z.y0 - y0, z.x1 - x1, z.y1 - y1].every(d => Math.abs(d) <= HOLGURA);
  return Math.abs(vistas.length - originales.length) <= margen
    && originales.filter(caja => !vistas.some(z => cerca(z, caja))).length <= margen;
}
