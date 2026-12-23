// Reads the motion tracks that hornear.py writes in Blender: where each piece is in each sample.
//
// The binary is 16-bit integers (little-endian), piece after piece. Each one has seven columns in a row (x, y, z
// in millimeters; w, x, y, z of the rotation × 32767) of `meta.n` values, and each value is the difference from
// the one before: what is still becomes zeros, and gzip removes them. The difference wraps around when it leaves
// 16 bits.

const COLUMNAS = 7, GIRO = 32767;

/**
 * `meta`: { n: samples, moviles: [names, in the order of the binary], visibles: { nombre: [[sample, 0|1], …] } }.
 * Returns { muestra(i, nombre) → { p: [x, y, z] in meters, q: [x, y, z, w], visible } }. Out of range, the first
 * or the last one.
 */
export function leerPistas(buffer, { n, moviles, visibles }) {
  const valores = new Int16Array(buffer.slice(0));
  if (valores.length !== n * COLUMNAS * moviles.length)
    throw new Error(`las pistas no cuadran: ${valores.length} valores para ${moviles.length} piezas de ${n} muestras`);
  for (let inicio = 0; inicio < valores.length; inicio += n)
    for (let i = 1; i < n; i++) valores[inicio + i] += valores[inicio + i - 1];  // Int16Array already wraps around by itself
  const puesto = new Map(moviles.map((nombre, i) => [nombre, i]));

  function muestra(i, nombre) {
    if (!puesto.has(nombre)) throw new Error(`no hay pista de «${nombre}»`);
    const k = Math.min(n - 1, Math.max(0, i));
    const v = c => valores[(puesto.get(nombre) * COLUMNAS + c) * n + k];
    const [w, x, y, z] = [v(3), v(4), v(5), v(6)].map(e => e / GIRO);
    const modulo = Math.hypot(x, y, z, w) || 1;
    let visible = true;
    for (const [desde, seVe] of visibles[nombre]) if (desde <= k) visible = seVe === 1;
    return { p: [v(0) / 1000, v(1) / 1000, v(2) / 1000], q: [x / modulo, y / modulo, z / modulo, w / modulo], visible };
  }
  return { muestra };
}
