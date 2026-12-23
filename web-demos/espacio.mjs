// The point cloud of "Where is Carlos?", as generadores/espacio.py writes it.

/**
 * `bytes`: an ArrayBuffer with, in this order, x, y, z of each point (16 bits, unsigned, from `min` to `max`), its
 * color (red, green and blue, one byte each) and the frame it comes from (0 or 1). Returns { sitios (positions, in
 * meters), colores, fotos }.
 */
export function nubeDe(bytes, { puntos, min, max }) {
  if (bytes.byteLength !== puntos * 10) throw new Error(`la nube tiene ${bytes.byteLength} bytes, y no son los de ${puntos} puntos`);
  const enteros = new Uint16Array(bytes, 0, 3 * puntos), sitios = new Float32Array(3 * puntos);
  for (let i = 0; i < sitios.length; i++) sitios[i] = min[i % 3] + (max[i % 3] - min[i % 3]) * enteros[i] / 65535;
  return { sitios, colores: new Uint8Array(bytes, 6 * puntos, 3 * puntos), fotos: new Uint8Array(bytes, 9 * puntos, puntos) };
}
