// A row of whole percentages that always adds up to 100.

/**
 * The row with `clave` set to `valor` (an integer from 0 to 100). The others share what is left in the proportion
 * they had; if they were all zero, equally. What is left over after rounding goes to those that lose the most.
 */
export function repartir(fila, clave, valor) {
  const demas = Object.keys(fila).filter(k => k !== clave), queda = 100 - valor;
  const suma = demas.reduce((s, k) => s + fila[k], 0);
  const justo = demas.map(k => (suma ? queda * fila[k] / suma : queda / demas.length));
  const partes = justo.map(Math.floor);
  const sobra = queda - partes.reduce((a, b) => a + b, 0);
  const porResto = demas.map((_, i) => i).sort((a, b) => (justo[b] - partes[b]) - (justo[a] - partes[a]));
  for (const i of porResto.slice(0, sobra)) partes[i]++;
  return Object.fromEntries(Object.keys(fila).map(k => [k, k === clave ? valor : partes[demas.indexOf(k)]]));
}
