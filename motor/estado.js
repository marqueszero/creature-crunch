// This JSON-serializable object holds the complete game state.
export const VERSAO = 1

export const estadoNovo = semente => ({
  versao: VERSAO,
  quadros: 0,
  sorteio: semente >>> 0,
  cena: null,                                       // scene currently on screen
  cursorDevido: false,                              // after a click or scene change, restoring the cursor triggers IdleInform
  variaveis: { aventura: {}, cenas: {} },           // loaded scenes only, with scene and actor data in { cena: {}, atores: {} }
  guardadas: {},                                    // scene → variables retained across unloads
  presoHa: 0,                                       // consecutive frames stuck in a wait (socorro.js)
  proximoCanal: 0,
  canais: { video: [], som: [] },                   // channel number → current queue ID
  fases: {},                                        // queue ID → 'espera' (waiting) or 'ativa' (active). Missing queues have finished.
  midias: {},                                       // scene → videos, pending orders and cursors
  som: { ondas: [], caudas: {}, fixas: {}, fades: [], volume: 65535 },
  avisosSom: [],                                    // completed sounds whose notifications have yet to reach the script
  temporizadores: { proximo: 0, passos: 0, lista: [] },
  pedidos: [],                                      // prompts and messages for the page
  pergunta: null,                                   // key awaiting a reply, with code, answers and text in { codigo, respostas, texto }
})

export const midiaNova = () => ({
  videos: [],                                       // in start order
  reservas: {},                                     // retain the layer between videos in a queue
  esperas: [],                                      // orders still waiting on a channel
  avisos: [],                                       // video pauses and endings still awaiting notification
  cursorVisivel: false, cursor: 0, cursores: {},
})

export const copia = v => JSON.parse(JSON.stringify(v))
export const carregada = (e, cena) => cena in e.variaveis.cenas
/** Numeric value seen by the script. Channels use their number and booleans use 0 or 1. */
export const numero = v => typeof v === 'object' && v?.canal ? v.numero : Number(v)

/** Use the original MSVCRT scaling, including the upper bound plus one when the draw is 32767. */
export function sortear(e, de, ate) {
  if (!(de >= 0 && de <= ate && ate <= 32767)) throw new Error(`sorteio de ${de} a ${ate}`)
  e.sorteio = (Math.imul(e.sorteio, 214013) + 2531011) >>> 0
  return de + Math.floor((ate - de + 1) * ((e.sorteio >>> 16) & 32767) / 32767)
}
