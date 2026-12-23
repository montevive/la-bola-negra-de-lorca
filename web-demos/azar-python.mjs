// Python 3's random.Random with a text seed: the same Mersenne Twister (MT19937) and the same numbers. Only what
// the generator of days uses. Reference: Lib/random.py and Modules/_randommodule.c in CPython.
const N = 624, M = 397;

export class AzarPython {
  /** Like random.Random(semilla): the key is the text in UTF-8 followed by its SHA-512, read as a single number. */
  static async crear(semilla) {
    const texto = new TextEncoder().encode(semilla);
    const bytes = new Uint8Array(texto.length + 64);
    bytes.set(texto);
    bytes.set(new Uint8Array(await crypto.subtle.digest('SHA-512', texto)), texto.length);
    const clave = [];                                      // 32-bit words, least significant first
    for (let fin = bytes.length; fin > 0; fin -= 4) {
      let palabra = 0;
      for (const b of bytes.subarray(Math.max(0, fin - 4), fin)) palabra = palabra * 256 + b;
      clave.push(palabra);
    }
    while (clave.length > 1 && clave.at(-1) === 0) clave.pop();
    return new AzarPython(clave);
  }

  #m = new Uint32Array(N);
  #i = N;
  /** The last number azar() gave. */
  ultimo = null;

  constructor(clave) {                                     // init_by_array
    const m = this.#m;
    const mezclado = i => m[i - 1] ^ (m[i - 1] >>> 30);
    m[0] = 19650218;
    for (let i = 1; i < N; i++) m[i] = Math.imul(1812433253, mezclado(i)) + i;
    let i = 1;
    const avanzar = () => { if (++i === N) { m[0] = m[N - 1]; i = 1; } };
    for (let k = 0; k < Math.max(N, clave.length); k++) {
      const j = k % clave.length;
      m[i] = (m[i] ^ Math.imul(mezclado(i), 1664525)) + clave[j] + j;
      avanzar();
    }
    for (let k = 1; k < N; k++) { m[i] = (m[i] ^ Math.imul(mezclado(i), 1566083941)) - i; avanzar(); }
    m[0] = 0x80000000;
  }

  #entero32() {
    const m = this.#m;
    if (this.#i === N) {
      for (let k = 0; k < N; k++) {
        const y = (m[k] & 0x80000000) | (m[(k + 1) % N] & 0x7fffffff);
        m[k] = m[(k + M) % N] ^ (y >>> 1) ^ (y & 1 ? 0x9908b0df : 0);
      }
      this.#i = 0;
    }
    let y = m[this.#i++];
    y ^= y >>> 11;
    y ^= (y << 7) & 0x9d2c5680;
    y ^= (y << 15) & 0xefc60000;
    return (y ^ (y >>> 18)) >>> 0;
  }

  /** random(): a number from 0 to 1, never 1. */
  azar() {
    const alto = this.#entero32() >>> 5, bajo = this.#entero32() >>> 6;
    return (this.ultimo = (alto * 2 ** 26 + bajo) / 2 ** 53);
  }

  /** An integer from 0 to n − 1, for n below 2³². */
  bajo(n) {
    const sobran = Math.clz32(n);
    let r;
    do r = this.#entero32() >>> sobran; while (r >= n);
    return r;
  }

  /** choice(lista) */
  elegir(lista) { return lista[this.bajo(lista.length)]; }

  /** choices(opciones, weights=pesos)[0]. Weights count relative to each other: they do not have to add up to 1. */
  conPesos(opciones, pesos) {
    let total = 0;
    const hasta = pesos.map(p => (total += p)), tirada = this.azar() * total;
    const i = hasta.findIndex(h => tirada < h);
    return opciones[i < 0 ? opciones.length - 1 : i];
  }
}
