// The agent's generator of days, in JavaScript: agente_lorca/circunstancias.py with the same rolls in the same
// order. Each day has its own randomness, from «seed:day number». From the day before it only inherits the kind of
// day, which says which row of probabilities applies, and the recent events, which are not repeated.
import { AzarPython } from './azar-python.mjs';

// Outside the hot months, a hot day is a cold one; its row of probabilities is the same.
const EN_INVIERNO = { calor: 'frio' }, FILA_DE = { frio: 'calor' };
const MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];

/** A row of probabilities that cannot be rolled. `motivo`: 'cero' (all zeros) or 'negativa' (a negative one). */
export class ErrorDeFila extends Error {
  constructor(motivo, fila) {
    super(motivo === 'cero' ? `la fila «${fila}» suma cero: no hay ningún día que pueda venir después` : `la fila «${fila}» tiene una probabilidad negativa`);
    Object.assign(this, { name: 'ErrorDeFila', motivo, fila });
  }
}

function comprobar(markov) {
  for (const [fila, pesos] of Object.entries(markov)) {
    const lista = Object.values(pesos);
    if (lista.some(p => p < 0)) throw new ErrorDeFila('negativa', fila);
    if (!lista.some(p => p > 0)) throw new ErrorDeFila('cero', fila);
  }
}

// Dates are YYYY-MM-DD text: they are compared as they are.
const sumarDias = (fecha, n) => new Date(Date.parse(fecha) + n * 86_400_000).toISOString().slice(0, 10);
const toca = (ancla, fecha) => ancla.fecha === fecha || (ancla.anual === true && ancla.fecha.slice(5) === fecha.slice(5) && ancla.fecha < fecha);

/**
 * The first `dias` days. `config`: { simulacion, limites: { max_dias }, cupos, markov }, like the config.json of a
 * run; `calendario`: config/calendario.toml, with the dates as text.
 *
 * Each day: { dia, fecha, lugar, tipo, presentes, tiempo, sucesos, cupo } and where it comes from: `tipoFijo`,
 * whether the calendar sets the kind of day; `sucesosFijos`, how many events, the first ones, the calendar sets;
 * `fila`, the row of probabilities the kind was drawn from; and `tirada`, the number from 0 to 1 that came out
 * (both null if nothing was rolled).
 */
export async function generarDias({ config, calendario, dias, semilla = config.simulacion.semilla }) {
  const { simulacion: sim, limites, cupos, markov } = config, lista = calendario.sucesos.lista;
  comprobar(markov);
  const salida = [], recientes = new Map();                // event from the list → last day it came up
  let anterior = null;
  for (let n = 1; n <= dias; n++) {
    const azar = await AzarPython.crear(`${semilla}:${n}`);
    const fecha = sumarDias(sim.fecha_inicio, n - 1), mes = Number(fecha.slice(5, 7));
    const anclas = calendario.ancla.filter(a => toca(a, fecha));

    let tipo = anclas.find(a => a.tipo)?.tipo, fila = null, tirada = null;
    const tipoFijo = Boolean(tipo);
    if (!tipo && !anterior) tipo = sim.tipo_dia_inicial;
    else if (!tipo) {
      fila = FILA_DE[anterior] ?? anterior;
      tipo = azar.conPesos(Object.keys(markov[fila]), Object.values(markov[fila]));
      tirada = azar.ultimo;
    }
    if (!sim.meses_calor.includes(mes)) tipo = EN_INVIERNO[tipo] ?? tipo;

    const fuera = tipo === 'fuera';
    const viene = p => !(p.desde && fecha < p.desde) && !(p.hasta && fecha > p.hasta) && azar.azar() < p[fuera ? 'fuera' : 'huerta'];
    const presentes = new Set([...calendario.persona.filter(viene).map(p => p.id), ...anclas.flatMap(a => a.presentes ?? [])]);

    const sucesos = anclas.map(a => a.texto);
    if (azar.azar() < sim.probabilidad_suceso) {
      const libres = lista.filter(s => !recientes.has(s) || n - recientes.get(s) > sim.dias_sin_repetir_suceso);
      if (libres.length) {
        const suceso = azar.elegir(libres);
        sucesos.push(suceso);
        recientes.set(suceso, n);
      }
    }
    if (n === limites.max_dias) sucesos.push(calendario.ultimo_dia.texto);

    salida.push({
      dia: n, fecha, lugar: fuera ? 'Granada' : sim.lugar, tipo, presentes: [...presentes],
      tiempo: azar.elegir(calendario.tiempo[MESES[mes - 1]]), sucesos, cupo: cupos[tipo],
      tipoFijo, sucesosFijos: anclas.length, fila, tirada,
    });
    anterior = tipo;
  }
  return salida;
}
